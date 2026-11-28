"""Cover resolution with a persistent cache.

The cache lives in its own SQLite file (covers.db) so the read-only
catalog database (books.db) is never modified.
Rollback: delete covers.db (or DROP TABLE cover_cache).

Statuses: FOUND, NOT_FOUND (confirmed absence, long TTL),
ERROR (temporary failure, exponential backoff).
"""

import difflib
import os
import re
import sqlite3
import threading
import unicodedata
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx

from backend.app.services.isbn_utils import (
    isbn_variants,
    normalize_isbn,
    open_library_cover_url,
)

COVERS_DB_PATH = Path(
    os.getenv("COVERS_DB_PATH", "")
    or Path(__file__).resolve().parents[2] / "data" / "covers.db"
)
GOOGLE_API_KEY = os.getenv("GOOGLE_BOOKS_API_KEY")  # optional
TIMEOUT = httpx.Timeout(5.0)
FOUND_TTL = timedelta(days=90)
NOT_FOUND_TTL = timedelta(days=30)
ERROR_BASE = timedelta(minutes=5)
ERROR_MAX = timedelta(days=1)
TITLE_THRESHOLD = 0.8
# Google serves a ~540-byte blank JPEG when it has no real image; the
# smallest genuine cover seen in validation was ~2.9 KB.
MIN_IMAGE_BYTES = 1000
ALLOWED_IMAGE_HOSTS = ("books.google.com", "covers.openlibrary.org")
MAX_CONCURRENT = threading.BoundedSemaphore(4)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS cover_cache (
    isbn TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    source TEXT,
    url TEXT,
    matched_title TEXT,
    checked_at TEXT NOT NULL,
    retry_after TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0
)
"""

_inflight: dict[str, threading.Lock] = {}
_inflight_guard = threading.Lock()


class TemporaryError(Exception):
    """Provider failure that must not be cached as a confirmed absence."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


# Additive migration (v2). Rollback: restore the pre-migration backup of
# covers.db (the new columns are simply ignored by the old code).
_V2_COLUMNS = {
    "strategy": "INTEGER NOT NULL DEFAULT 1",   # 2 = ISBN + title/author
    "match_type": "TEXT",                       # isbn | title_author
    "needs_review": "INTEGER NOT NULL DEFAULT 0",
    "matched_authors": "TEXT",
    # v3: validation workflow. verified | pending | rejected
    "validation": "TEXT",
    "validation_reason": "TEXT",
}
STRATEGY_VERSION = 2


def _connect() -> sqlite3.Connection:
    COVERS_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(COVERS_DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute(_SCHEMA)
    existing = {r[1] for r in conn.execute("PRAGMA table_info(cover_cache)")}
    for name, ddl in _V2_COLUMNS.items():
        if name not in existing:
            conn.execute(f"ALTER TABLE cover_cache ADD COLUMN {name} {ddl}")
    # Backfill (idempotent): exact-ISBN / Open Library hits stay verified;
    # unreviewed title/author matches become pending and are hidden.
    conn.execute(
        "UPDATE cover_cache SET status='PENDING_REVIEW', validation='pending',"
        " validation_reason='legacy_unreviewed', needs_review=1"
        " WHERE validation IS NULL AND status='FOUND'"
        " AND match_type='title_author'")
    conn.execute(
        "UPDATE cover_cache SET validation='verified',"
        " validation_reason=CASE WHEN source='openlibrary'"
        " THEN 'openlibrary' ELSE 'isbn' END"
        " WHERE validation IS NULL AND status='FOUND'")
    conn.commit()
    return conn


def get_cached(isbn: str) -> dict | None:
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT * FROM cover_cache WHERE isbn = ?", (isbn,)
        ).fetchone()
    return dict(row) if row else None


def _store(isbn, status, source=None, url=None, title=None, attempts=0,
           match_type=None, needs_review=0, authors=None,
           validation=None, reason=None, ttl=None):
    now = _now()
    if ttl is not None:
        retry = now + ttl
    elif status in ("FOUND", "PENDING_REVIEW"):
        retry = now + FOUND_TTL
    elif status == "NOT_FOUND":
        retry = now + NOT_FOUND_TTL
    else:
        retry = now + min(
            ERROR_BASE * (2 ** max(attempts - 1, 0)), ERROR_MAX
        )
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT OR REPLACE INTO cover_cache (isbn, status, source, url,"
            " matched_title, checked_at, retry_after, attempts, strategy,"
            " match_type, needs_review, matched_authors, validation,"
            " validation_reason)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (isbn, status, source, url, title, now.isoformat(),
             retry.isoformat(), attempts, STRATEGY_VERSION, match_type,
             needs_review, authors, validation, reason),
        )


def _is_fresh(row: dict) -> bool:
    if row.get("validation_reason") == "human":
        return True
    # Absences recorded before the title/author strategy must be retried.
    if (row["status"] == "NOT_FOUND"
            and row.get("strategy", 1) < STRATEGY_VERSION):
        return False
    return datetime.fromisoformat(row["retry_after"]) > _now()


def safe_image_url(url: str | None) -> str | None:
    """Accept only https URLs on allow-listed hosts (anti-SSRF/XSS)."""
    if not url:
        return None
    url = url.replace("http://", "https://", 1)
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_IMAGE_HOSTS:
        return None
    return url


def _norm_title(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", text.lower()).split())


def titles_match(expected: str, found: str) -> bool:
    a, b = _norm_title(expected), _norm_title(found)
    if not a or not b:
        return False
    a_main = _norm_title(expected.split(":")[0]) or a
    b_main = _norm_title(found.split(":")[0]) or b
    ratio = max(
        difflib.SequenceMatcher(None, a, b).ratio(),
        difflib.SequenceMatcher(None, a_main, b_main).ratio(),
    )
    return ratio >= TITLE_THRESHOLD


def _try_open_library(isbn: str, client: httpx.Client) -> str | None:
    url = open_library_cover_url(isbn, "L")
    try:
        resp = client.head(url, follow_redirects=True)
    except httpx.HTTPError as exc:
        raise TemporaryError(str(exc)) from exc
    if resp.status_code == 404:
        return None
    if resp.status_code == 200:
        return url
    raise TemporaryError(f"openlibrary HTTP {resp.status_code}")


def _try_google_books(isbn, title, client) -> tuple[str, str] | None:
    params = {"q": f"isbn:{isbn}", "maxResults": 5}
    if GOOGLE_API_KEY:
        params["key"] = GOOGLE_API_KEY
    try:
        resp = client.get(
            "https://www.googleapis.com/books/v1/volumes", params=params
        )
    except httpx.HTTPError as exc:
        raise TemporaryError(str(exc)) from exc
    if resp.status_code == 429 or resp.status_code >= 500:
        raise TemporaryError(f"google HTTP {resp.status_code}")
    if resp.status_code != 200:
        return None
    try:
        items = resp.json().get("items") or []
    except (ValueError, AttributeError) as exc:
        raise TemporaryError("malformed response") from exc
    wanted = isbn_variants(isbn)
    for item in items:
        if not isinstance(item, dict):
            continue
        info = item.get("volumeInfo") or {}
        ids = {
            normalize_isbn(i.get("identifier"))
            for i in info.get("industryIdentifiers") or []
            if isinstance(i, dict)
        }
        if not (ids & wanted):
            continue  # exact ISBN match required
        found_title = info.get("title") or ""
        if not titles_match(title, found_title):
            continue
        links = info.get("imageLinks") or {}
        image = safe_image_url(
            links.get("thumbnail") or links.get("smallThumbnail")
        )
        if image and _image_is_real(image, client):
            return image, found_title
    return None


def _image_is_real(url: str, client: httpx.Client) -> bool:
    """Reject blank placeholder images (found image != good cover)."""
    try:
        resp = client.get(url, follow_redirects=True)
    except httpx.HTTPError as exc:
        raise TemporaryError(str(exc)) from exc
    if resp.status_code == 429 or resp.status_code >= 500:
        raise TemporaryError(f"image HTTP {resp.status_code}")
    return (
        resp.status_code == 200
        and resp.headers.get("content-type", "").startswith("image/")
        and len(resp.content) >= MIN_IMAGE_BYTES
    )


_ROLE = re.compile(
    r"\((?:translator|editor|illustrator|adapter|foreword|introduction|"
    r"narrator|contributor)[^)]*\)", re.I)
TITLE_AUTHOR_THRESHOLD = 0.9


def author_surnames(author: str | None) -> set[str]:
    """Surnames usable for verification; empty when the credit is ambiguous
    (translator/editor/illustrator credits are not the work's author)."""
    if not author or _ROLE.search(author):
        return set()
    out = set()
    for name in re.split(r"\s+(?:and|&)\s+|[;,]", author):
        tokens = _norm_title(name).split()
        if tokens and len(tokens[-1]) >= 3:
            out.add(tokens[-1])
    return out


_GUIDE_MARKERS = re.compile(
    r"\b(study guide|reading guide|teacher'?s? guide|summary|summaries|"
    r"analysis|analyses|cliffs?\s?notes|spark\s?notes|companion|workbook|"
    r"commentary|critical|essays? on|notes on|a guide to|guide to|"
    r"lesson plan|quiz|trivia|film script|screenplay)\b", re.I)
_BAD_CATEGORIES = re.compile(
    r"study aids|literary criticism|language arts|education", re.I)


def _publisher_compatible(expected: str | None, found: str | None) -> bool:
    a = _norm_title(expected or "").split()
    b = _norm_title(found or "").split()
    if not a or not b:
        return False
    if set(a) & set(b):
        return True
    common = 0
    for x, y in zip(a[0], b[0]):
        if x != y:
            break
        common += 1
    return common >= 6


def assess_candidate(title, author, publisher, info) -> tuple[str, list[str]]:
    """Classify a title/author candidate.

    Returns ("rejected", reasons) for guides/commentary/other works,
    ("verified", ["strict_title_author"]) only when every strict criterion
    holds (same work, same author alone, compatible publisher and language),
    otherwise ("pending", reasons) - to be validated by a human.
    """
    found_title = info.get("title") or ""
    subtitle = info.get("subtitle") or ""
    categories = " ".join(info.get("categories") or [])
    if (_GUIDE_MARKERS.search(f"{found_title} {subtitle}")
            or _BAD_CATEGORIES.search(categories)
            or (info.get("printType") and info["printType"] != "BOOK")):
        return "rejected", ["guide_or_commentary"]

    reasons = []
    exact = _norm_title(title.split(":")[0]) == _norm_title(
        found_title.split(":")[0])
    if not exact:
        reasons.append("title_not_exact")
    if subtitle and ":" not in title:
        reasons.append("subtitle_differs")
    surnames = author_surnames(author)
    found_authors = [a for a in (info.get("authors") or [])
                     if isinstance(a, str)]
    extra = [a for a in found_authors
             if not (surnames & set(_norm_title(a).split()))]
    if extra:
        reasons.append("extra_author")
    # An unknown publisher (missing on either side) cannot contradict the
    # match; only two known, incompatible publishers make it ambiguous.
    if (_norm_title(publisher or "") and _norm_title(info.get("publisher") or "")
            and not _publisher_compatible(publisher, info.get("publisher"))):
        reasons.append("publisher_mismatch")
    if (info.get("language") or "") != "en":
        reasons.append("language_not_en")
    if reasons:
        return "pending", reasons
    return "verified", ["strict_title_author"]


def _try_google_title_author(title, author, client, publisher=""):
    """Title+author fallback. Returns the best non-rejected candidate with
    its validation state, or None."""
    surnames = author_surnames(author)
    main_title = title.split(":")[0].strip()
    if not surnames or not _norm_title(main_title):
        return None
    params = {
        "q": f'intitle:"{main_title}" inauthor:"{sorted(surnames)[0]}"',
        "maxResults": 10,
    }
    if GOOGLE_API_KEY:
        params["key"] = GOOGLE_API_KEY
    try:
        resp = client.get(
            "https://www.googleapis.com/books/v1/volumes", params=params)
    except httpx.HTTPError as exc:
        raise TemporaryError(str(exc)) from exc
    if resp.status_code == 429 or resp.status_code >= 500:
        raise TemporaryError(f"google HTTP {resp.status_code}")
    if resp.status_code != 200:
        return None
    try:
        items = resp.json().get("items") or []
    except (ValueError, AttributeError) as exc:
        raise TemporaryError("malformed response") from exc
    ranked = []
    for item in items:
        if not isinstance(item, dict):
            continue
        info = item.get("volumeInfo") or {}
        found_title = info.get("title") or ""
        found_authors = [
            a for a in (info.get("authors") or []) if isinstance(a, str)]
        author_tokens = {t for a in found_authors
                         for t in _norm_title(a).split()}
        if not (surnames & author_tokens):
            continue
        ratio = difflib.SequenceMatcher(
            None, _norm_title(main_title),
            _norm_title(found_title.split(":")[0])).ratio()
        if ratio < TITLE_AUTHOR_THRESHOLD:
            continue
        links = info.get("imageLinks") or {}
        image = safe_image_url(
            links.get("thumbnail") or links.get("smallThumbnail"))
        if not image:
            continue
        validation, reasons = assess_candidate(title, author, publisher, info)
        if validation == "rejected":
            continue
        ranked.append((validation != "verified", len(reasons), -ratio, image,
                       found_title, "; ".join(found_authors), validation,
                       ",".join(reasons)))
    for cand in sorted(ranked, key=lambda c: c[:3]):
        _, _, _, image, found_title, authors, validation, reason = cand
        if _image_is_real(image, client):
            return image, found_title, authors, validation, reason
    return None


# ---- human review ---------------------------------------------------------
def set_review(isbn: str, approve: bool) -> dict | None:
    """Record a human decision on a pending title/author match."""
    isbn = normalize_isbn(isbn)
    row = get_cached(isbn) if isbn else None
    if not row or row["validation"] != "pending":
        return None
    if approve:
        _store(isbn, "FOUND", row["source"], row["url"], row["matched_title"],
               match_type=row["match_type"], authors=row["matched_authors"],
               validation="verified", reason="human")
    else:
        _store(isbn, "NOT_FOUND", validation="rejected", reason="human",
               ttl=timedelta(days=365))
    return get_cached(isbn)


def set_manual_cover(raw_isbn: str, url: str, note: str = "",
                     client: httpx.Client | None = None) -> dict:
    """Record a cover found by hand (e.g. by browsing Open Library).

    The URL must be on an allow-listed host and point to a real image.
    Stored as a human decision: never overwritten by automatic resolution.
    """
    isbn = normalize_isbn(raw_isbn)
    safe = safe_image_url(url)
    if not isbn or not safe:
        raise ValueError("invalid ISBN or image host not allowed")
    own = client is None
    client = client or httpx.Client(timeout=TIMEOUT)
    try:
        if not _image_is_real(safe, client):
            raise ValueError("URL is not a real image")
    finally:
        if own:
            client.close()
    _store(isbn, "FOUND", "manual", safe, note or None,
           match_type="manual", validation="verified", reason="human",
           ttl=timedelta(days=365))
    return _public(get_cached(isbn))


def list_pending() -> list[dict]:
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM cover_cache WHERE validation='pending'"
            " ORDER BY checked_at").fetchall()
    return [dict(r) for r in rows]


def _public(row: dict) -> dict:
    """Public view. Only verified covers expose a URL."""
    verified = row["status"] == "FOUND" and row.get("validation") == "verified"
    return {
        "isbn": row["isbn"],
        "status": row["status"] if row["status"] != "FOUND" or verified
        else "PENDING_REVIEW",
        "url": row.get("url") if verified else None,
        "source": row.get("source") if verified else None,
        "match_type": row.get("match_type"),
        "validation": row.get("validation"),
        "needs_review": row.get("validation") == "pending",
    }


def _resolve_uncached(isbn, title, client, attempts, author="",
                      publisher="") -> dict:
    temp_error = False
    try:
        url = _try_open_library(isbn, client)
        if url:
            _store(isbn, "FOUND", "openlibrary", url, title,
                   validation="verified", reason="openlibrary")
            return get_cached(isbn)
    except TemporaryError:
        temp_error = True
    try:
        hit = _try_google_books(isbn, title, client)
        if hit:
            _store(isbn, "FOUND", "google_books", hit[0], hit[1],
                   match_type="isbn", validation="verified", reason="isbn")
            return get_cached(isbn)
    except TemporaryError:
        temp_error = True
    if not temp_error:
        try:
            hit = _try_google_title_author(title, author, client, publisher)
            if hit:
                image, found_title, authors, validation, reason = hit
                _store(isbn,
                       "FOUND" if validation == "verified" else "PENDING_REVIEW",
                       "google_books", image, found_title,
                       match_type="title_author",
                       needs_review=int(validation == "pending"),
                       authors=authors, validation=validation, reason=reason)
                return get_cached(isbn)
        except TemporaryError:
            temp_error = True
    if temp_error:
        _store(isbn, "ERROR", attempts=attempts + 1)
    else:
        _store(isbn, "NOT_FOUND")
    return get_cached(isbn)


def resolve_cover(
    raw_isbn: str,
    title: str,
    client: httpx.Client | None = None,
    force: bool = False,
    author: str = "",
    publisher: str = "",
) -> dict:
    """Resolve a cover. Never raises on provider failure."""
    isbn = normalize_isbn(raw_isbn)
    if not isbn:
        return {"isbn": raw_isbn, "status": "INVALID", "url": None,
                "source": None}

    cached = get_cached(isbn)
    if cached and not force and _is_fresh(cached):
        return _public(cached)

    with _inflight_guard:
        lock = _inflight.setdefault(isbn, threading.Lock())
    with lock:
        cached = get_cached(isbn)  # dedup: another thread may have finished
        if cached and not force and _is_fresh(cached):
            return _public(cached)
        attempts = (cached or {}).get("attempts", 0)
        own = client is None
        client = client or httpx.Client(timeout=TIMEOUT)
        try:
            with MAX_CONCURRENT:
                return _public(
                    _resolve_uncached(isbn, title, client, attempts, author,
                                      publisher)
                )
        finally:
            if own:
                client.close()
            with _inflight_guard:
                _inflight.pop(isbn, None)
