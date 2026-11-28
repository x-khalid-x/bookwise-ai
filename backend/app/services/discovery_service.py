"""Discovery features built on the read-only M3 artifacts.

Three recommendation strategies, always labelled in the response:
- "m3": the real M3 engine (known Book-Crossing users only);
- "content": cosine similarity on M1's TF-IDF matrix between a profile built
  from favorites/ratings/preferences and the catalog (NOT part of M3);
- "popular": M0 popularity ranking.

Explanations only state what was actually computed. Scores are rankings or
similarities, never probabilities of satisfaction.
"""

import threading

import numpy as np

from backend.app.services import catalog_service
from backend.app.services.recommendation_service import (
    get_m3_engine,
    get_recommendations,
)

_lock = threading.Lock()
_index: dict[str, int] | None = None
_m0_rank: dict[str, int] | None = None

POSITIVE_RATING = 4
NEGATIVE_RATING = 2


def _deps():
    return get_m3_engine().engine


def _isbn_index() -> dict[str, int]:
    global _index
    if _index is None:
        with _lock:
            if _index is None:
                isbns = _deps().m3_m1_idx_to_isbn
                _index = {str(i): n for n, i in enumerate(isbns)}
    return _index


def _m0_ranks() -> dict[str, int]:
    global _m0_rank
    if _m0_rank is None:
        with _lock:
            if _m0_rank is None:
                _m0_rank = {i: n + 1 for n, i in
                            enumerate(_deps().m3_m1_m0_ranked_isbns)}
    return _m0_rank


def row_of(isbn: str) -> int | None:
    """Row of the ISBN in the TF-IDF matrix (case variants of X tolerated)."""
    index = _isbn_index()
    if isbn in index:
        return index[isbn]
    if isbn and isbn[-1] in "xX":
        return index.get(isbn[:-1] + isbn[-1].swapcase())
    return None


def _hydrate(entries: list[dict]) -> list[dict]:
    books = catalog_service.get_books([e["isbn"] for e in entries])
    items = []
    for entry in entries:
        book = books.get(entry["isbn"])
        if book is None:
            continue
        items.append({**book, **{k: v for k, v in entry.items()
                                 if k != "isbn"}})
    return items


# --------------------------------------------------------------- popular

def popular(top_k: int = 10, offset: int = 0) -> dict:
    ranking = _deps().m3_m1_m0_ranked_isbns
    chosen = ranking[offset:offset + top_k]
    ranks = _m0_ranks()
    entries = [{
        "isbn": isbn,
        "score": None,
        "explanation": {
            "kind": "popularity", "exact": True, "method": "M0",
            "text": "Populaire auprès des lecteurs.",
            "details": {"rank_m0": ranks[isbn]},
        },
    } for isbn in chosen]
    return {"strategy": "popular",
            "strategy_label": "Les livres du moment",
            "total": len(ranking), "items": _hydrate(entries)}


# --------------------------------------------------------------- content

def _top_by_similarity(similarity: np.ndarray, exclude_rows: set[int],
                       exclude_works: set[str], top_k: int) -> list[int]:
    deps = _deps()
    scores = np.where(deps.m3_common_eligible_mask, similarity, 0.0)
    for row in exclude_rows:
        scores[row] = 0.0
    pool = min(len(scores) - 1, max(top_k * 20, 200))
    candidates = np.argpartition(-scores, pool)[:pool]
    candidates = candidates[np.lexsort(
        (candidates, -scores[candidates]))]
    chosen, works = [], set(exclude_works)
    for row in candidates:
        if scores[row] <= 0:
            break
        work = deps.m3_m1_work_keys_array[row]
        if work in works:
            continue
        works.add(work)
        chosen.append(int(row))
        if len(chosen) >= top_k:
            break
    return chosen


def similar_books(isbn: str, top_k: int = 10) -> dict | None:
    """Books closest in content (title/author/publisher TF-IDF) to a book."""
    row = row_of(isbn)
    if row is None:
        return None
    source = catalog_service.get_book(isbn)
    title = source["title"] if source else "ce livre"
    deps = _deps()
    matrix = deps.m3_m1_balanced_matrix
    similarity = (matrix @ matrix[row].T).toarray().ravel()
    rows = _top_by_similarity(
        similarity, {row}, {deps.m3_m1_work_keys_array[row]}, top_k)
    isbns = deps.m3_m1_idx_to_isbn
    entries = [{
        "isbn": str(isbns[r]),
        "score": round(float(similarity[r]), 4),
        "explanation": {
            "kind": "content_similarity", "exact": True, "method": "M1-TFIDF",
            "text": f"Dans le même univers que « {title} ».",
            "details": {"cosine": round(float(similarity[r]), 4)},
        },
    } for r in rows]
    return {"isbn": isbn, "method": "M1-TFIDF cosinus",
            "items": _hydrate(entries)}


def _seed_weights(favorites: list[str], ratings: dict[str, int],
                  authors: list[str], keywords: list[str]) -> dict[str, dict]:
    """ISBN -> {weight, reason}. Favorites and good ratings weigh most."""
    seeds: dict[str, dict] = {}

    def add(isbn, weight, reason):
        if isbn not in seeds or weight > seeds[isbn]["weight"]:
            seeds[isbn] = {"weight": weight, "reason": reason}

    for term, label in [(a, "auteur") for a in authors] + \
                       [(k, "mot-clé") for k in keywords]:
        for isbn in catalog_service.search_isbns(term, limit=3):
            add(isbn, 0.4, f"votre préférence ({label} « {term} »)")
    for isbn in favorites:
        add(isbn, 1.0, "vos favoris")
    for isbn, rating in ratings.items():
        if rating >= POSITIVE_RATING:
            add(isbn, rating / 5, f"votre note de {rating}/5")
    return seeds


def content_recommendations(favorites, ratings, authors, keywords,
                            top_k: int = 10) -> dict:
    deps = _deps()
    matrix = deps.m3_m1_balanced_matrix
    seeds = _seed_weights(favorites, ratings, authors, keywords)
    rows = {}
    for isbn, info in seeds.items():
        r = row_of(isbn)
        if r is not None:
            rows[isbn] = (r, info)
    if not rows:
        return {"strategy": "content", "items": [], "seeds": 0}

    profile = None
    for r, info in rows.values():
        part = matrix[r] * info["weight"]
        profile = part if profile is None else profile + part
    norm = np.sqrt(profile.multiply(profile).sum())
    profile = profile / norm if norm > 0 else profile
    similarity = (matrix @ profile.T).toarray().ravel()

    known = set(favorites) | set(ratings)
    exclude_rows = {r for r, _ in rows.values()}
    exclude_rows |= {row_of(i) for i in known if row_of(i) is not None}
    exclude_works = {deps.m3_m1_work_keys_array[r] for r in exclude_rows}
    chosen = _top_by_similarity(similarity, exclude_rows, exclude_works, top_k)

    isbns = deps.m3_m1_idx_to_isbn
    seed_list = list(rows.items())
    seed_matrix = matrix[[r for _, (r, _) in seed_list]]
    entries = []
    for r in chosen:
        per_seed = (seed_matrix @ matrix[r].T).toarray().ravel()
        best = int(np.argmax(per_seed))
        seed_isbn, (_, info) = seed_list[best]
        entries.append({
            "isbn": str(isbns[r]),
            "score": round(float(similarity[r]), 4),
            "explanation": {
                "kind": "content_similarity", "exact": True,
                "method": "M1-TFIDF (profil, hors M3)",
                "text": f"{info['reason']}.",
                "details": {"closest_seed_isbn": seed_isbn,
                            "cosine_to_seed": round(float(per_seed[best]), 4),
                            "profile_cosine": round(float(similarity[r]), 4)},
            },
        })
    return {"strategy": "content", "items": _hydrate(entries),
            "seeds": len(rows)}


# -------------------------------------------------------------------- m3

def _as_rank(value) -> int | None:
    # The engine returns ranks as floats when a column holds missing values.
    return None if value is None or value != value else int(value)


def m3_explanation(source: str, rank_m1, rank_m2) -> dict:
    rank_m1, rank_m2 = _as_rank(rank_m1), _as_rank(rank_m2)
    details = {"source": source, "rank_m1": rank_m1, "rank_m2": rank_m2}
    if source == "M1+M2":
        text = ("Dans le même univers que vos lectures, et apprécié par des "
                "lecteurs aux goûts proches des vôtres.")
    elif source == "M1":
        text = "Dans le même univers que vos lectures précédentes."
    elif source == "M2":
        text = "Apprécié par des lecteurs ayant des goûts similaires."
    else:
        text = "Populaire auprès des lecteurs."
    return {"kind": "m3_fusion", "exact": True, "method": "M3-RRF",
            "text": text, "details": details}


def m3_recommendations(user_id: int, top_k: int = 10) -> dict:
    result = get_recommendations(user_id=user_id, top_k=top_k)
    for item in result["items"]:
        item["explanation"] = m3_explanation(
            item["source"], item["rank_m1"], item["rank_m2"])
    return {"strategy": "m3", "user_id": user_id,
            "items": result["items"]}


def is_known_m3_user(user_id: int) -> bool:
    return int(user_id) in _deps().m3_m1_user_to_idx


# ------------------------------------------------------------ personalised

def personalised(favorites, ratings, authors, keywords, top_k: int = 10) -> dict:
    """Suggestions for a profile described by its tastes (no storage needed).

    Content strategy when the tastes give a seed, otherwise the popular list.
    Shared by the stored-profile route and the browser-profile route.
    """
    result = content_recommendations(favorites, ratings, authors, keywords, top_k)
    if result["items"]:
        return {
            "strategy": "content",
            "strategy_label": "Choisi pour vous",
            "note": ("Des suggestions inspirées de vos favoris, de vos notes "
                     "et de vos préférences. Plus vous ajoutez de livres, "
                     "plus elles s'affinent."),
            "items": result["items"],
        }
    popular_result = popular(top_k)
    return {**popular_result, "note": (
        "Ajoutez des livres à vos favoris ou notez vos lectures pour "
        "recevoir des suggestions personnalisées. En attendant, voici les "
        "livres du moment.")}
