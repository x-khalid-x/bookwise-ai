"""Shared pytest fixtures.

Two kinds of tests live in `backend/tests`:

* **autonomous tests** run anywhere. When the real catalogue is absent they use a small
  synthetic SQLite catalogue (same schema as the real one) built in a temporary directory;
* **integration tests** (`@pytest.mark.integration`, listed in INTEGRATION below) need the real
  catalogue (`backend/data/books.db`) and/or the real M3 artifacts (`M3_ENGINE_DIR` or
  `models/m3_engine`). They are **skipped, with an explicit reason, only when those files are
  missing**; when the files are present they run and any failure is a real failure.

    pytest backend/tests -m "not integration"   # autonomous suite, no private data
    pytest backend/tests -m integration         # needs the real data
    pytest backend/tests                        # everything

The synthetic catalogue never touches the application code: tests only redirect the catalogue
path with `monkeypatch`.
"""

import sqlite3
from pathlib import Path

import pytest

from backend.app.services import catalog_service, recommendation_service

REAL_CATALOG = Path(catalog_service.DATABASE_PATH)
REAL_ENGINE = Path(recommendation_service.ENGINE_DIR) / "m3_service.py"
HAS_CATALOG = REAL_CATALOG.is_file()
HAS_ENGINE = REAL_ENGINE.is_file()

# Tests whose assertions rely on the real catalogue (122 668 books) or on the real M3 artifacts.
INTEGRATION_FILES = {"test_m3_integration.py"}
INTEGRATION = {
    # real catalogue content (122 668 books)
    "test_catalog_pagination_and_search",
    "test_catalog_sort_and_author_filter",
    # recommendation routes: load the real M3 / TF-IDF artifacts
    "test_tastes_give_content_suggestions_without_storing_anything",
    "test_stateless_matches_the_stored_profile_result",
    "test_no_tastes_gives_the_popular_list",
    "test_server_profiles_are_disabled_in_browser_mode",
    "test_popular_is_ranked_and_explained",
    "test_similar_books_exclude_the_book_and_duplicates",
    "test_new_profile_gets_popular_books_with_a_note",
    "test_content_strategy_for_a_new_user_excludes_known_books",
    "test_low_ratings_do_not_seed_recommendations",
    "test_profile_linked_to_known_user_uses_real_m3",
    "test_linking_an_unknown_m3_user_is_rejected",
    "test_m3_endpoint_explanations_match_engine_ranks",
    "test_m3_unknown_user_is_404",
    "test_m3_is_deterministic",
    "test_user_facing_texts_are_plain_language",
    "test_dataset_users_cannot_be_queried",
    "test_expensive_routes_have_a_stricter_budget",
    "test_oversized_request_bodies_are_refused",
}

SYNTHETIC_BOOKS = 400
KNOWN_TEST_ISBNS = ("0439136350", "0060163097", "0446678430", "0306406152", "0061092576")


def _build_synthetic_catalog(path: Path) -> None:
    """Deterministic fake catalogue: same schema and FTS5 setup as the real `books.db`."""
    connection = sqlite3.connect(path)
    connection.executescript("""
        CREATE TABLE books (
            isbn TEXT PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL,
            publisher TEXT NOT NULL, cover_url TEXT NOT NULL, cover_large_url TEXT NOT NULL);
        CREATE VIRTUAL TABLE books_fts USING fts5(
            title, author, content='books', content_rowid='rowid',
            tokenize='unicode61 remove_diacritics 2');
    """)
    topics = ["Garden", "Harbour", "Orchard", "Lantern", "Compass", "Meadow", "Quarry", "Violin"]
    surnames = ["Aldermoor", "Brightwell", "Castellane", "Dunmore", "Everhart", "Falconer"]
    rows = []
    for n in range(SYNTHETIC_BOOKS):
        isbn = f"9{n:09d}"
        title = f"The {topics[n % len(topics)]} of Volume {n}"
        author = f"Ada {surnames[n % len(surnames)]}"
        rows.append((isbn, title, author, f"Press {n % 7}",
                     f"https://covers.example.invalid/{isbn}-M.jpg",
                     f"https://covers.example.invalid/{isbn}-L.jpg"))
    # ISBNs referenced by the tests (identifiers only: titles and authors are invented).
    for k, isbn in enumerate(KNOWN_TEST_ISBNS):
        rows.append((isbn, f"Invented Test Title {k}", f"Test Author {k}", "Test Press",
                     f"https://covers.example.invalid/{isbn}-M.jpg",
                     f"https://covers.example.invalid/{isbn}-L.jpg"))
    connection.executemany("INSERT INTO books VALUES (?,?,?,?,?,?)", rows)
    connection.execute("INSERT INTO books_fts(rowid, title, author) SELECT rowid, title, author FROM books")
    connection.commit()
    connection.close()


@pytest.fixture(scope="session")
def synthetic_catalog(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("synthetic") / "books.db"
    _build_synthetic_catalog(path)
    return path


@pytest.fixture()
def catalog_min_total() -> int:
    """Lower bound of the catalogue size: the real one is large, the synthetic one is small."""
    return 100_000 if HAS_CATALOG else SYNTHETIC_BOOKS


def pytest_configure(config):
    config.addinivalue_line("markers", "integration: needs the real catalogue and/or the real M3 artifacts")


def pytest_collection_modifyitems(config, items):
    for item in items:
        if item.fspath.basename in INTEGRATION_FILES or item.originalname in INTEGRATION:
            item.add_marker(pytest.mark.integration)
            missing = [name for name, ok in (("backend/data/books.db", HAS_CATALOG),
                                             ("M3 artifacts (models/m3_engine or M3_ENGINE_DIR)", HAS_ENGINE)) if not ok]
            if missing:
                item.add_marker(pytest.mark.skip(reason="integration test: missing " + ", ".join(missing)))


@pytest.fixture(autouse=True)
def _use_synthetic_catalog_when_real_one_is_absent(request, monkeypatch):
    if HAS_CATALOG or request.node.get_closest_marker("integration"):
        return
    monkeypatch.setattr(catalog_service, "DATABASE_PATH", request.getfixturevalue("synthetic_catalog"))
