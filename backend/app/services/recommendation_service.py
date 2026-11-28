"""FastAPI integration for the existing M3 engine."""

from functools import lru_cache
from pathlib import Path
import importlib.util
import os
import math
import sqlite3

import pandas as pd

from backend.app.services.catalog_service import get_books


PROJECT_ROOT = Path(__file__).resolve().parents[3]

# M3_ENGINE_DIR selects another engine directory, e.g. the memory-compact
# re-encoding `models/m3_engine_compact` (same predictions, see
# docs/CLOUD_HOSTING.md). Default: the original artifacts.
ENGINE_DIR = Path(
    os.getenv("M3_ENGINE_DIR")
    or PROJECT_ROOT / "models" / "m3_engine"
)

ENGINE_SERVICE_PATH = (
    ENGINE_DIR / "m3_service.py"
)


@lru_cache(maxsize=1)
def get_m3_engine():
    """Load the M3 engine once per Python process."""

    if not ENGINE_SERVICE_PATH.is_file():
        raise RuntimeError(
            "M3 service file not found."
        )

    spec = importlib.util.spec_from_file_location(
        "bookwise_backend_m3_service",
        ENGINE_SERVICE_PATH
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            "Unable to import M3 service."
        )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module.M3RecommendationService(
        engine_dir=ENGINE_DIR
    )


def serialize_value(value):
    """Convert NumPy/Pandas values into JSON-safe values."""

    if value is None:
        return None

    if isinstance(value, (dict, list, tuple)):
        if isinstance(value, dict):
            return {
                str(key): serialize_value(item)
                for key, item in value.items()
            }
        return [
            serialize_value(item)
            for item in value
        ]

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float):
        if not math.isfinite(value):
            return None

    return value



def get_book_covers(isbns: list[str]):
    """Fetch book covers with one read-only SQLite query."""

    if not isbns:
        return {}

    db_path = (
        PROJECT_ROOT / "backend" / "data" / "books.db"
    )

    if not db_path.is_file():
        raise RuntimeError(
            "Book catalog database not found."
        )

    placeholders = ",".join("?" for _ in isbns)

    query = f"""
        SELECT isbn, cover_url, cover_large_url
        FROM books
        WHERE isbn IN ({placeholders})
    """

    connection = sqlite3.connect(
        db_path.as_uri() + "?mode=ro",
        uri=True
    )

    try:
        rows = connection.execute(
            query,
            isbns
        ).fetchall()
    finally:
        connection.close()

    return {
        str(isbn): {
            "cover_url": cover_url or None,
            "cover_large_url": cover_large_url or None,
        }
        for isbn, cover_url, cover_large_url in rows
    }


def get_recommendations(user_id: int, top_k: int = 10):
    """Return detailed recommendations from the trained M3.

    The engine returns ISBN, score, source and ranks; titles, authors,
    publishers and covers come from the read-only catalogue database. The
    engine's own `books_catalog.csv` holds exactly the same metadata (checked
    on all 122,668 books) but costs ~25 MB of RAM and a transient memory spike.
    """

    if top_k < 1:
        raise ValueError(
            "top_k must be greater than or equal to 1."
        )

    engine = get_m3_engine()

    ranked = engine.recommend(
        user_id=user_id,
        top_k=top_k
    )

    if not isinstance(ranked, pd.DataFrame):
        raise RuntimeError(
            "Unexpected M3 recommendation result."
        )

    required_columns = {
        "ISBN",
        "score",
        "source",
        "rank_m1",
        "rank_m2",
    }

    missing = required_columns - set(ranked.columns)

    if missing:
        raise RuntimeError(
            f"Missing M3 columns: {sorted(missing)}"
        )

    isbns = ranked["ISBN"].astype(str).tolist()
    books = get_books(isbns)
    covers = get_book_covers(isbns)

    items = []

    for record in ranked.to_dict(orient="records"):

        isbn = str(record["ISBN"])
        book = books.get(isbn)

        if book is None:
            raise RuntimeError(
                "Some recommendations are missing from the catalog."
            )

        item = {
            "isbn": isbn,
            "title": serialize_value(book["title"]),
            "author": serialize_value(book["author"]),
            "publisher": serialize_value(book["publisher"]),
            "score": serialize_value(record["score"]),
            "source": serialize_value(record["source"]),
            "rank_m1": serialize_value(record["rank_m1"]),
            "rank_m2": serialize_value(record["rank_m2"]),
        }

        book_covers = covers.get(isbn, {})

        item["cover_url"] = book_covers.get("cover_url")
        item["cover_large_url"] = book_covers.get(
            "cover_large_url"
        )

        items.append(item)

    return {
        "user_id": int(user_id),
        "top_k": int(top_k),
        "count": len(items),
        "items": items,
    }
