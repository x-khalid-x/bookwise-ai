"""Read-only SQLite catalog access."""

from pathlib import Path
from contextlib import closing
import re
import sqlite3
import unicodedata

DATABASE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "books.db"
)

BOOK_COLUMNS = """
    isbn,
    title,
    author,
    publisher,
    cover_url,
    cover_large_url
"""


def get_connection():
    uri = DATABASE_PATH.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(
        uri,
        uri=True,
        timeout=10
    )
    connection.row_factory = sqlite3.Row
    return connection


def normalize_search(query: str | None):
    """Build a safe FTS5 prefix query from user input."""

    if not query or not query.strip():
        return None

    # Keep Unicode letters and numbers.
    # Treat punctuation as separators.
    terms = re.findall(
        r"[^\W_]+",
        unicodedata.normalize("NFKC", query),
        flags=re.UNICODE
    )

    if not terms:
        return None

    # Require at least one searchable token.
    # One-character alphabetic terms such as C
    # are too broad for the catalog.
    terms = [
        term for term in terms
        if len(term) >= 2 or term.isdigit()
    ]

    if not terms:
        return None

    return " ".join(
        '"' + term.replace('"', '""') + '"*'
        for term in terms
    )


def get_book(isbn: str):
    with closing(get_connection()) as connection:
        row = connection.execute(
            f"SELECT {BOOK_COLUMNS} "
            "FROM books WHERE isbn = ?",
            (isbn,)
        ).fetchone()

    return dict(row) if row else None


SORTS = {
    "relevance": None,
    "title": "b.title COLLATE NOCASE, b.isbn",
    "author": "b.author COLLATE NOCASE, b.isbn",
}


def _like(value: str) -> str:
    escaped = (value.replace("\\", "\\\\")
               .replace("%", "\\%").replace("_", "\\_"))
    return f"%{escaped}%"


def list_books(
    page: int = 1,
    page_size: int = 20,
    query: str | None = None,
    sort: str = "relevance",
    author: str | None = None,
):
    offset = (page - 1) * page_size
    if sort not in SORTS:
        raise ValueError("invalid sort")

    expression = normalize_search(query)
    author = (author or "").strip() or None

    # Distinguish an empty search from punctuation-only
    # or unsupported search terms.
    if query and query.strip() and expression is None:
        return {
            "items": [],
            "total": 0,
            "page": page,
            "page_size": page_size,
            "pages": 0
        }

    where, args = [], []
    if author:
        where.append("b.author LIKE ? ESCAPE '\\'")
        args.append(_like(author))
    extra = (" AND " + " AND ".join(where)) if where else ""
    order = SORTS[sort] or ("rank, b.isbn" if expression else "b.isbn")
    columns = ", ".join(f"b.{c.strip()}" for c in BOOK_COLUMNS.split(","))

    with closing(get_connection()) as connection:

        if expression:
            source = ("books_fts JOIN books AS b ON b.rowid = books_fts.rowid "
                      "WHERE books_fts MATCH ?")
            params = [expression, *args]
        else:
            source = "books AS b WHERE 1 = 1"
            params = list(args)

        total = connection.execute(
            f"SELECT COUNT(*) FROM {source}{extra}", params
        ).fetchone()[0]

        rows = connection.execute(
            f"SELECT {columns} FROM {source}{extra} "
            f"ORDER BY {order} LIMIT ? OFFSET ?",
            [*params, page_size, offset]
        ).fetchall()

    return {
        "items": [dict(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size
    }


def get_books(isbns: list[str]) -> dict[str, dict]:
    """Fetch several books in one read-only query, keyed by ISBN."""

    unique = list(dict.fromkeys(isbns))
    if not unique:
        return {}

    result: dict[str, dict] = {}
    with closing(get_connection()) as connection:
        for start in range(0, len(unique), 500):
            chunk = unique[start:start + 500]
            marks = ",".join("?" for _ in chunk)
            rows = connection.execute(
                f"SELECT {BOOK_COLUMNS} FROM books "
                f"WHERE isbn IN ({marks})",
                chunk,
            ).fetchall()
            result.update({row["isbn"]: dict(row) for row in rows})
    return result


def search_isbns(query: str, limit: int = 5) -> list[str]:
    """Return the best FTS matches for a free-text query."""

    expression = normalize_search(query)
    if not expression:
        return []
    with closing(get_connection()) as connection:
        rows = connection.execute(
            """
            SELECT b.isbn
            FROM books_fts
            JOIN books AS b ON b.rowid = books_fts.rowid
            WHERE books_fts MATCH ?
            ORDER BY rank, b.isbn
            LIMIT ?
            """,
            (expression, limit),
        ).fetchall()
    return [row["isbn"] for row in rows]
