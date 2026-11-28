"""API tests: catalog, profiles, favorites, ratings, recommendations.

The real M3 artifacts are read (read-only); user data goes to a temporary
database, never to the real `app.db`.
"""

import re

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import user_service

HARRY = "0439136350"
KNOWN_USER = 99


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(user_service, "APP_DB_PATH", tmp_path / "app.db")
    return TestClient(app)


@pytest.fixture()
def pid(client):
    return client.post("/api/profiles", json={}).json()["id"]


# ----------------------------------------------------------- catalog

def test_catalog_pagination_and_search(client):
    page = client.get("/api/books", params={"page": 2, "page_size": 5}).json()
    assert page["page"] == 2 and len(page["items"]) == 5
    assert page["total"] > 100000
    found = client.get("/api/books", params={"q": "harry potter"}).json()
    assert found["total"] > 0
    empty = client.get("/api/books", params={"q": "zzzqqqxxx"}).json()
    assert empty["items"] == [] and empty["total"] == 0


def test_catalog_validation_and_not_found(client):
    assert client.get("/api/books", params={"page": 0}).status_code == 422
    assert client.get("/api/books", params={"page_size": 101}).status_code == 422
    assert client.get("/api/books/0000000000X9").status_code == 404


# ----------------------------------------------------------- profiles

def test_profile_lifecycle_and_isolation(client):
    a = client.post("/api/profiles", json={"display_name": " Ada  L "}).json()
    b = client.post("/api/profiles", json={}).json()
    assert a["display_name"] == "Ada L" and a["id"] != b["id"]
    client.put(f"/api/profiles/{a['id']}/favorites/{HARRY}")
    assert client.get(f"/api/profiles/{a['id']}").json()["favorites_count"] == 1
    assert client.get(f"/api/profiles/{b['id']}").json()["favorites_count"] == 0
    assert client.delete(f"/api/profiles/{a['id']}").status_code == 204
    assert client.get(f"/api/profiles/{a['id']}").status_code == 404


def test_unknown_or_malformed_profile_is_404(client):
    assert client.get("/api/profiles/" + "0" * 32).status_code == 404
    assert client.get("/api/profiles/not-an-id").status_code == 422
    assert client.put(f"/api/profiles/{'0' * 32}/favorites/{HARRY}"
                      ).status_code == 404


def test_favorites_persist_across_connections(client, pid):
    assert client.put(f"/api/profiles/{pid}/favorites/{HARRY}"
                      ).status_code == 204
    client.put(f"/api/profiles/{pid}/favorites/{HARRY}")  # idempotent
    assert user_service.list_favorites(pid) == [HARRY]
    library = client.get(f"/api/profiles/{pid}/library").json()
    assert [b["isbn"] for b in library] == [HARRY]
    assert library[0]["favorite"] is True
    client.delete(f"/api/profiles/{pid}/favorites/{HARRY}")
    assert client.get(f"/api/profiles/{pid}/library").json() == []


def test_favorite_of_unknown_book_is_rejected(client, pid):
    assert client.put(f"/api/profiles/{pid}/favorites/9999999999"
                      ).status_code == 404


def test_ratings_validate_and_update(client, pid):
    url = f"/api/profiles/{pid}/ratings/{HARRY}"
    assert client.put(url, json={"rating": 6}).status_code == 422
    assert client.put(url, json={"rating": 0}).status_code == 422
    assert client.put(url, json={"rating": 3}).status_code == 204
    assert client.put(url, json={"rating": 5}).status_code == 204
    assert user_service.list_ratings(pid) == {HARRY: 5}
    assert client.delete(url).status_code == 204
    assert user_service.list_ratings(pid) == {}


def test_preferences_are_cleaned_and_limited(client, pid):
    body = {"authors": ["Stephen King", "stephen king", "  "],
            "keywords": ["dragons"]}
    out = client.put(f"/api/profiles/{pid}/preferences", json=body).json()
    assert out["authors"] == ["Stephen King"]
    assert out["keywords"] == ["dragons"]
    too_many = {"authors": [f"a{i}" for i in range(11)]}
    assert client.put(f"/api/profiles/{pid}/preferences",
                      json=too_many).status_code == 422


# ------------------------------------------------------ recommendations

def test_popular_is_ranked_and_explained(client):
    data = client.get("/api/recommendations/popular",
                      params={"top_k": 8}).json()
    assert data["strategy"] == "popular" and len(data["items"]) == 8
    ranks = [i["explanation"]["details"]["rank_m0"] for i in data["items"]]
    assert ranks == sorted(ranks) and len(set(ranks)) == 8
    assert all(i["explanation"]["exact"] for i in data["items"])


def test_popular_validation(client):
    assert client.get("/api/recommendations/popular",
                      params={"top_k": 0}).status_code == 422


def test_similar_books_exclude_the_book_and_duplicates(client):
    data = client.get(f"/api/books/{HARRY}/similar",
                      params={"top_k": 10}).json()
    isbns = [i["isbn"] for i in data["items"]]
    assert HARRY not in isbns and len(set(isbns)) == len(isbns) > 0
    scores = [i["score"] for i in data["items"]]
    assert scores == sorted(scores, reverse=True)
    assert all(0 < s <= 1 for s in scores)


def test_similar_unknown_book_is_404(client):
    assert client.get("/api/books/9999999999/similar").status_code == 404


def test_new_profile_gets_popular_books_with_a_note(client, pid):
    data = client.get(f"/api/profiles/{pid}/recommendations").json()
    assert data["strategy"] == "popular" and data["note"]


def test_content_strategy_for_a_new_user_excludes_known_books(client, pid):
    client.put(f"/api/profiles/{pid}/favorites/{HARRY}")
    client.put(f"/api/profiles/{pid}/ratings/0446678430", json={"rating": 5})
    data = client.get(f"/api/profiles/{pid}/recommendations",
                      params={"top_k": 10}).json()
    assert data["strategy"] == "content"
    isbns = [i["isbn"] for i in data["items"]]
    assert HARRY not in isbns and "0446678430" not in isbns
    assert len(set(isbns)) == len(isbns) > 0
    assert all(i["explanation"]["kind"] == "content_similarity"
               and "hors M3" in i["explanation"]["method"]
               for i in data["items"])


def test_low_ratings_do_not_seed_recommendations(client, pid):
    client.put(f"/api/profiles/{pid}/ratings/{HARRY}", json={"rating": 1})
    data = client.get(f"/api/profiles/{pid}/recommendations").json()
    assert data["strategy"] == "popular"


def test_profile_linked_to_known_user_uses_real_m3(client, pid):
    ok = client.patch(f"/api/profiles/{pid}",
                      json={"m3_user_id": KNOWN_USER})
    assert ok.status_code == 200
    data = client.get(f"/api/profiles/{pid}/recommendations",
                      params={"top_k": 5}).json()
    assert data["strategy"] == "m3" and len(data["items"]) == 5
    for item in data["items"]:
        ex = item["explanation"]
        assert ex["kind"] == "m3_fusion"
        assert ex["details"]["source"] in {"M1", "M2", "M1+M2", "M0_fallback"}


def test_linking_an_unknown_m3_user_is_rejected(client, pid):
    assert client.patch(f"/api/profiles/{pid}",
                        json={"m3_user_id": 987654321}).status_code == 422


def test_m3_endpoint_explanations_match_engine_ranks(client):
    data = client.get(f"/api/recommendations/{KNOWN_USER}",
                      params={"top_k": 10}).json()
    isbns = [i["isbn"] for i in data["items"]]
    assert len(set(isbns)) == len(isbns) == 10
    for item in data["items"]:
        d = item["explanation"]["details"]
        assert d["rank_m1"] == item["rank_m1"]
        assert d["rank_m2"] == item["rank_m2"]
        assert all(r is None or isinstance(r, int)
                   for r in (d["rank_m1"], d["rank_m2"]))
        assert ".0" not in item["explanation"]["text"]
        assert item["score"] >= 0


def test_m3_unknown_user_is_404(client):
    assert client.get("/api/recommendations/987654321").status_code == 404
    assert client.get("/api/recommendations/1",
                      params={"top_k": 0}).status_code == 422


def test_m3_is_deterministic(client):
    first = client.get(f"/api/recommendations/{KNOWN_USER}").json()["items"]
    second = client.get(f"/api/recommendations/{KNOWN_USER}").json()["items"]
    assert [i["isbn"] for i in first] == [i["isbn"] for i in second]


# ------------------------------------------- reading shelf, sort, filter

def test_reading_shelf_statuses(client, pid):
    url = f"/api/profiles/{pid}/shelf/{HARRY}"
    assert client.put(url, json={"status": "done"}).status_code == 422
    assert client.put(url, json={"status": "reading"}).status_code == 204
    assert client.put(url, json={"status": "finished"}).status_code == 204
    library = client.get(f"/api/profiles/{pid}/library").json()
    assert library[0]["isbn"] == HARRY and library[0]["status"] == "finished"
    assert client.get(f"/api/profiles/{pid}").json()["shelf_count"] == 1
    assert client.delete(url).status_code == 204
    assert client.get(f"/api/profiles/{pid}/library").json() == []


def test_shelf_rejects_unknown_book_and_profile(client, pid):
    assert client.put(f"/api/profiles/{pid}/shelf/9999999999",
                      json={"status": "to_read"}).status_code == 404
    assert client.put(f"/api/profiles/{'0' * 32}/shelf/{HARRY}",
                      json={"status": "to_read"}).status_code == 404


def test_catalog_sort_and_author_filter(client):
    by_title = client.get("/api/books", params={
        "q": "harry potter", "sort": "title", "page_size": 20}).json()
    titles = [b["title"].lower() for b in by_title["items"]]
    assert titles == sorted(titles)
    tolkien = client.get("/api/books", params={
        "author": "tolkien", "page_size": 20}).json()
    assert tolkien["total"] > 0
    assert all("tolkien" in b["author"].lower() for b in tolkien["items"])
    assert client.get("/api/books", params={"sort": "price"}
                      ).status_code == 422
    wildcard = client.get("/api/books", params={"author": "100%"}).json()
    assert wildcard["total"] == 0  # % is not a wildcard


TECHNICAL_WORDS = ("M0", "M1", "M2", "M3", "cosinus", "TF-IDF", "score",
                   "rang", "filtrage", "modèle", "algorithme", "RRF")


def _assert_plain(response):
    texts = [response.get("strategy_label") or "", response.get("note") or ""]
    texts += [i["explanation"]["text"] for i in response["items"]]
    for text in texts:
        for word in TECHNICAL_WORDS:
            assert word.lower() not in text.lower(), (word, text)
        # Book titles in « » may contain digits; the wording must not.
        wording = re.sub(r"«[^»]*»", "", text)
        assert not any(ch.isdigit() for ch in wording), text


def test_user_facing_texts_are_plain_language(client, pid):
    _assert_plain(client.get("/api/recommendations/popular").json())
    _assert_plain(client.get(f"/api/books/{HARRY}/similar").json()
                  | {"strategy_label": "", "note": ""})
    client.put(f"/api/profiles/{pid}/favorites/{HARRY}")
    _assert_plain(client.get(f"/api/profiles/{pid}/recommendations").json())
    client.patch(f"/api/profiles/{pid}", json={"m3_user_id": KNOWN_USER})
    _assert_plain(client.get(f"/api/profiles/{pid}/recommendations").json())
