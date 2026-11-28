"""Cover resolver tests — all network access is mocked."""

import httpx
import pytest

from backend.app.services import cover_service as cs
from backend.app.services.isbn_utils import (
    isbn10_to_13,
    isbn13_to_10,
    normalize_isbn,
)

ISBN10 = "0306406152"
ISBN13 = "9780306406157"
TITLE = "The Way Things Work"


@pytest.fixture(autouse=True)
def tmp_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cs, "COVERS_DB_PATH", tmp_path / "covers.db")


def google_payload(isbn=ISBN13, title=TITLE,
                   image="http://books.google.com/x?zoom=1"):
    return {"items": [{"volumeInfo": {
        "title": title,
        "industryIdentifiers": [{"type": "ISBN_13", "identifier": isbn}],
        "imageLinks": {"thumbnail": image},
    }}]}


def make_client(ol=404, google=None, google_status=200, counter=None,
                raise_exc=None, image_size=5000):
    def handler(request: httpx.Request):
        if counter is not None:
            counter.append(str(request.url))
        if raise_exc:
            raise raise_exc
        if request.url.host == "covers.openlibrary.org":
            return httpx.Response(ol)
        if request.url.host == "books.google.com":
            return httpx.Response(
                200, content=b"x" * image_size,
                headers={"content-type": "image/jpeg"})
        if request.url.host == "www.googleapis.com":
            if google_status != 200:
                return httpx.Response(google_status)
            if google == "malformed":
                return httpx.Response(200, content=b"<html>")
            return httpx.Response(200, json=google or {})
        return httpx.Response(500)
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_isbn_helpers():
    assert normalize_isbn(ISBN10) == ISBN10
    assert normalize_isbn("978-0-306-40615-7") == ISBN13
    assert normalize_isbn("1234567890") is None
    assert normalize_isbn("") is None
    assert isbn10_to_13(ISBN10) == ISBN13
    assert isbn13_to_10(ISBN13) == ISBN10


def test_invalid_isbn():
    assert cs.resolve_cover("abc", TITLE)["status"] == "INVALID"


def test_open_library_available():
    r = cs.resolve_cover(ISBN10, TITLE, make_client(ol=200))
    assert r["status"] == "FOUND" and r["source"] == "openlibrary"


def test_google_fallback_isbn10_matches_isbn13():
    r = cs.resolve_cover(ISBN10, TITLE, make_client(google=google_payload()))
    assert r["status"] == "FOUND" and r["source"] == "google_books"
    assert r["url"].startswith("https://books.google.com/")


def test_google_title_mismatch_rejected():
    c = make_client(google=google_payload(title="Cooking for Dogs"))
    assert cs.resolve_cover(ISBN10, TITLE, c)["status"] == "NOT_FOUND"


def test_google_isbn_mismatch_rejected():
    c = make_client(google=google_payload(isbn="9780306406164"))
    assert cs.resolve_cover(ISBN10, TITLE, c)["status"] == "NOT_FOUND"


def test_untrusted_image_host_rejected():
    c = make_client(google=google_payload(image="https://evil.example/a.jpg"))
    assert cs.resolve_cover(ISBN10, TITLE, c)["status"] == "NOT_FOUND"


def test_incomplete_metadata():
    c = make_client(google={"items": [{"volumeInfo": {}}, "junk"]})
    assert cs.resolve_cover(ISBN10, TITLE, c)["status"] == "NOT_FOUND"


def test_negative_cache_avoids_requests():
    calls = []
    cs.resolve_cover(ISBN10, TITLE, make_client(counter=calls))
    n = len(calls)
    r = cs.resolve_cover(ISBN10, TITLE, make_client(counter=calls))
    assert r["status"] == "NOT_FOUND" and len(calls) == n


def test_positive_cache_avoids_requests():
    calls = []
    cs.resolve_cover(ISBN10, TITLE, make_client(ol=200, counter=calls))
    n = len(calls)
    cs.resolve_cover(ISBN10, TITLE, make_client(ol=200, counter=calls))
    assert len(calls) == n


@pytest.mark.parametrize("status", [429, 503])
def test_provider_errors_are_temporary_not_negative(status):
    c = make_client(ol=status, google_status=status)
    r = cs.resolve_cover(ISBN10, TITLE, c)
    assert r["status"] == "ERROR"
    assert cs.get_cached(ISBN10)["attempts"] == 1


def test_timeout_and_offline_are_temporary():
    c = make_client(raise_exc=httpx.ConnectTimeout("t"))
    assert cs.resolve_cover(ISBN10, TITLE, c)["status"] == "ERROR"
    c = make_client(raise_exc=httpx.ConnectError("offline"))
    assert cs.resolve_cover(ISBN10, TITLE, c, force=True)["status"] == "ERROR"


def test_malformed_response_is_temporary():
    c = make_client(google="malformed")
    assert cs.resolve_cover(ISBN10, TITLE, c)["status"] == "ERROR"


def test_error_backoff_grows():
    c = make_client(ol=503, google_status=503)
    cs.resolve_cover(ISBN10, TITLE, c)
    first = cs.get_cached(ISBN10)["retry_after"]
    cs.resolve_cover(ISBN10, TITLE, c, force=True)
    row = cs.get_cached(ISBN10)
    assert row["attempts"] == 2 and row["retry_after"] > first


def test_endpoint_invalid_isbn():
    from fastapi.testclient import TestClient
    from backend.app.main import app
    assert TestClient(app).get("/api/covers/123").status_code == 422


def test_lowercase_x_isbn_is_canonicalised():
    lower, upper = "080442957x", "080442957X"
    assert normalize_isbn(lower) == upper == normalize_isbn(upper)
    from backend.app.services.isbn_utils import (
        isbn_variants, open_library_cover_url)
    assert open_library_cover_url(lower, "L") == (
        "https://covers.openlibrary.org/b/isbn/080442957X-L.jpg?default=false")
    assert open_library_cover_url("1234567890") is None
    assert open_library_cover_url(lower, "XL") is None
    assert isbn_variants(upper) == isbn_variants(upper)


def test_cache_key_is_shared_between_x_cases():
    calls = []
    cs.resolve_cover("080442957x", TITLE, make_client(ol=200, counter=calls))
    n = len(calls)
    r = cs.resolve_cover("080442957X", TITLE, make_client(ol=200, counter=calls))
    assert r["status"] == "FOUND" and len(calls) == n
    assert r["isbn"] == "080442957X"
    assert cs.get_cached("080442957x") is None  # no lower-case duplicate


def test_open_library_request_uses_upper_case_x():
    calls = []
    cs.resolve_cover("080442957x", TITLE, make_client(ol=200, counter=calls))
    assert any("/080442957X-L.jpg" in c for c in calls)
    assert not any("080442957x-" in c for c in calls)


def test_google_query_uses_upper_case_x():
    calls = []
    cs.resolve_cover("080442957x", TITLE, make_client(counter=calls))
    google = [c for c in calls if "googleapis" in c]
    assert google and "isbn%3A080442957X" in google[0]


def test_asin_and_spaced_isbn_are_invalid():
    for bad in ("B00001IVC7", "3442248027  3", "080442957y"):
        assert cs.resolve_cover(bad, TITLE)["status"] == "INVALID"


def test_blank_google_image_is_rejected():
    c = make_client(google=google_payload(), image_size=544)
    assert cs.resolve_cover(ISBN10, TITLE, c)["status"] == "NOT_FOUND"


def ta_payload(title="The Fighting Man", authors=("Gerald Seymour",),
               ids=("0061092576",), image=True, publisher="HarperPaperbacks",
               language="en", subtitle=None, categories=("Fiction / General",)):
    info = {"title": title, "authors": list(authors), "language": language,
            "publisher": publisher, "categories": list(categories),
            "printType": "BOOK",
            "industryIdentifiers": [
                {"type": "ISBN_10", "identifier": i} for i in ids]}
    if subtitle:
        info["subtitle"] = subtitle
    if image:
        info["imageLinks"] = {"thumbnail": "https://books.google.com/x?zoom=1"}
    return {"items": [{"volumeInfo": info}]}


def resolve_ta(payload, publisher="HarperCollins Publishers", force=False,
               **kw):
    return cs.resolve_cover(
        ISBN10, "The Fighting Man", make_client(google=payload, **kw),
        force=force, author="Gerald Seymour", publisher=publisher)


def test_strict_title_author_match_is_verified_and_shown():
    r = resolve_ta(ta_payload())  # other edition, compatible publisher
    assert r["status"] == "FOUND" and r["validation"] == "verified"
    assert r["match_type"] == "title_author" and r["url"]
    assert cs.get_cached(ISBN10)["validation_reason"] == "strict_title_author"


def test_ambiguous_edition_is_pending_and_hidden():
    # different publisher + other language + extra credited party
    r = resolve_ta(ta_payload(publisher="Anglo Egyptian Bookshop",
                              language="ar",
                              authors=("Gerald Seymour", "Some Bookshop")))
    assert r["status"] == "PENDING_REVIEW" and r["validation"] == "pending"
    assert r["url"] is None and r["needs_review"] is True
    row = cs.get_cached(ISBN10)
    assert row["url"]  # candidate kept for the reviewer
    assert "extra_author" in row["validation_reason"]
    assert "language_not_en" in row["validation_reason"]


def test_unknown_publisher_does_not_block_a_strict_match():
    r = resolve_ta(ta_payload(publisher=None))
    assert r["validation"] == "verified" and r["url"]
    assert cs.get_cached(ISBN10)["validation_reason"] == "strict_title_author"


def test_unknown_publisher_does_not_excuse_other_doubts():
    r = resolve_ta(ta_payload(publisher=None, authors=("Gerald Seymour", "X Y")))
    assert r["validation"] == "pending" and r["url"] is None
    r = resolve_ta(ta_payload(publisher=None, language="fr"), force=True)
    assert r["validation"] == "pending"


def test_known_but_different_publisher_stays_pending():
    r = resolve_ta(ta_payload(publisher="Totally Other House"))
    assert r["validation"] == "pending" and "publisher_mismatch" in \
        cs.get_cached(ISBN10)["validation_reason"]


def test_reading_guides_and_commentary_are_rejected():
    for bad in (
        ta_payload(subtitle="A Study Guide"),
        ta_payload(title="The Fighting Man: Summary and Analysis"),
        ta_payload(categories=("Study Aids / Book Notes",)),
        ta_payload(categories=("Literary Criticism / General",)),
    ):
        r = resolve_ta(bad, force=True)
        assert r["status"] == "NOT_FOUND" and r["url"] is None, bad


def test_similar_titles_and_different_works_are_rejected():
    for title in ("The Fighting Man Revisited", "The Fighting Men",
                  "Fighting Man of Mars"):
        r = resolve_ta(ta_payload(title=title), force=True)
        # never displayed: rejected outright or parked for human review
        assert r["status"] in ("NOT_FOUND", "PENDING_REVIEW"), title
        assert r["url"] is None and r["validation"] != "verified", title


def test_subtitle_difference_is_pending():
    r = resolve_ta(ta_payload(subtitle="Enriched edition"))
    assert r["validation"] == "pending"


def test_best_candidate_prefers_strict_over_ambiguous():
    ambiguous = ta_payload(publisher="Other House")["items"][0]
    strict = ta_payload()["items"][0]
    r = resolve_ta({"items": [ambiguous, strict]})
    assert r["validation"] == "verified"


def test_human_approval_and_rejection():
    resolve_ta(ta_payload(publisher="Other House"))
    assert cs.set_review(ISBN10, approve=True)["validation"] == "verified"
    pub = cs.resolve_cover(ISBN10, "The Fighting Man")
    assert pub["status"] == "FOUND" and pub["url"]
    # a human decision survives a forced re-resolution attempt elsewhere
    cs._store("9780306406157", "PENDING_REVIEW", "google_books", "https://books.google.com/y",
              "t", match_type="title_author", validation="pending")
    assert cs.set_review("9780306406157", approve=False)["validation"] == "rejected"
    r = cs.resolve_cover("9780306406157", TITLE, make_client(ol=200))
    assert r["status"] == "NOT_FOUND" and r["url"] is None  # no new network lookup


def test_set_review_only_applies_to_pending():
    cs.resolve_cover(ISBN10, TITLE, make_client(ol=200))
    assert cs.set_review(ISBN10, approve=False) is None
    assert cs.get_cached(ISBN10)["validation"] == "verified"


def test_exact_isbn_matches_stay_verified():
    r = cs.resolve_cover(ISBN10, TITLE, make_client(google=google_payload()))
    assert r["validation"] == "verified" and r["url"]


def test_legacy_rows_are_backfilled(tmp_path, monkeypatch):
    import sqlite3
    path = tmp_path / "legacy.db"
    conn = sqlite3.connect(path)
    conn.execute(cs._SCHEMA)
    for name, ddl in list(cs._V2_COLUMNS.items())[:4]:
        conn.execute(f"ALTER TABLE cover_cache ADD COLUMN {name} {ddl}")
    now = "2026-01-01T00:00:00+00:00"
    far = "2099-01-01T00:00:00+00:00"
    conn.execute("INSERT INTO cover_cache (isbn,status,source,url,matched_title,"
                 "checked_at,retry_after,attempts,strategy,match_type) VALUES "
                 "('A','FOUND','google_books','u','t',?,?,0,2,'isbn')", (now, far))
    conn.execute("INSERT INTO cover_cache (isbn,status,source,url,matched_title,"
                 "checked_at,retry_after,attempts,strategy,match_type) VALUES "
                 "('B','FOUND','google_books','u','t',?,?,0,2,'title_author')", (now, far))
    conn.commit(); conn.close()
    monkeypatch.setattr(cs, "COVERS_DB_PATH", path)
    a, b = cs.get_cached("A"), cs.get_cached("B")
    assert a["validation"] == "verified" and a["status"] == "FOUND"
    assert b["validation"] == "pending" and b["status"] == "PENDING_REVIEW"
    assert cs._public(b)["url"] is None


def test_isbn_match_is_not_flagged():
    r = cs.resolve_cover(ISBN10, TITLE, make_client(google=google_payload()))
    assert r["match_type"] == "isbn" and r["needs_review"] is False


def test_translator_credit_prevents_title_author_search():
    calls = []
    c = make_client(google=ta_payload(title=TITLE, authors=("David Macaulay",)),
                    counter=calls)
    r = cs.resolve_cover(ISBN10, TITLE, c, author="C. van Amerongen (translator)")
    assert r["status"] == "NOT_FOUND"
    assert len([u for u in calls if "googleapis" in u]) == 1  # ISBN query only


def test_other_author_is_rejected():
    c = make_client(google=ta_payload(authors=("Someone Else",)))
    r = cs.resolve_cover(ISBN10, "The Fighting Man", c, author="Gerald Seymour")
    assert r["status"] == "NOT_FOUND"


def test_partial_title_is_rejected():
    c = make_client(google=ta_payload(title="The Fighting Man Ssb Special"))
    r = cs.resolve_cover(ISBN10, "The Fighting Man", c, author="Gerald Seymour")
    assert r["status"] == "NOT_FOUND"


def test_title_author_without_image_or_blank_image_rejected():
    c = make_client(google=ta_payload(image=False))
    assert cs.resolve_cover(ISBN10, "The Fighting Man", c,
                            author="Gerald Seymour")["status"] == "NOT_FOUND"
    c = make_client(google=ta_payload(), image_size=544)
    assert cs.resolve_cover(ISBN10, "The Fighting Man", c, force=True,
                            author="Gerald Seymour")["status"] == "NOT_FOUND"


def test_old_not_found_is_retried_with_new_strategy():
    cs._store(ISBN10, "NOT_FOUND")
    import sqlite3
    conn = sqlite3.connect(cs.COVERS_DB_PATH)
    conn.execute("UPDATE cover_cache SET strategy = 1"); conn.commit(); conn.close()
    calls = []
    cs.resolve_cover(ISBN10, TITLE, make_client(counter=calls))
    assert calls  # was not served from the stale negative cache


def test_migration_adds_columns_to_old_schema(tmp_path, monkeypatch):
    import sqlite3
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.execute(cs._SCHEMA)
    conn.execute("INSERT INTO cover_cache VALUES ('X','FOUND','google_books',"
                 "'u','t','2026-01-01T00:00:00+00:00','2099-01-01T00:00:00+00:00',0)")
    conn.commit(); conn.close()
    monkeypatch.setattr(cs, "COVERS_DB_PATH", path)
    row = cs.get_cached("X")
    assert row["strategy"] == 1 and row["needs_review"] == 0 and row["url"] == "u"


def test_manual_cover_is_verified_and_protected():
    c = make_client(ol=200)
    # openlibrary image host mock returns 200 with no body -> too small
    import pytest as _pt
    with _pt.raises(ValueError):
        cs.set_manual_cover(ISBN10, "https://covers.openlibrary.org/b/id/1-L.jpg", client=c)
    with _pt.raises(ValueError):
        cs.set_manual_cover(ISBN10, "https://evil.example/x.jpg", client=c)
    with _pt.raises(ValueError):
        cs.set_manual_cover("123", "https://books.google.com/x", client=c)

    def handler(request):
        return httpx.Response(200, content=b"x" * 5000,
                              headers={"content-type": "image/jpeg"})
    ok = httpx.Client(transport=httpx.MockTransport(handler))
    r = cs.set_manual_cover(ISBN10, "https://covers.openlibrary.org/b/id/1-L.jpg", "note", ok)
    assert r["status"] == "FOUND" and r["validation"] == "verified"
    assert cs.get_cached(ISBN10)["validation_reason"] == "human"
    # not overwritten by automatic resolution, even when forced-stale
    again = cs.resolve_cover(ISBN10, TITLE, make_client(ol=404))
    assert again["url"] == r["url"]
