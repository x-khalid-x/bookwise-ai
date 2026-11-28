"""Application data: local anonymous profiles, favorites, ratings.

Stored in a separate SQLite database (`app.db`), never in the catalog.
A profile is identified by an unguessable random id that the browser keeps
(no password: this is a local demonstration profile, not an account).
"""

import json
import os
import re
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

APP_DB_PATH = Path(os.getenv("APP_DB_PATH") or (
    Path(__file__).resolve().parents[2] / "data" / "app.db"))

MAX_PREFERENCES = 10
MAX_TEXT = 80
PROFILE_ID = re.compile(r"^[0-9a-f]{32}$")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    id TEXT PRIMARY KEY,
    display_name TEXT,
    m3_user_id INTEGER,
    authors TEXT NOT NULL DEFAULT '[]',
    keywords TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS favorites (
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    isbn TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (profile_id, isbn)
);
CREATE TABLE IF NOT EXISTS shelf (
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    isbn TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('to_read', 'reading', 'finished')),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (profile_id, isbn)
);
CREATE TABLE IF NOT EXISTS ratings (
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    isbn TEXT NOT NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (profile_id, isbn)
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    APP_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(APP_DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(_SCHEMA)
    return conn


def valid_profile_id(profile_id: str) -> bool:
    return bool(PROFILE_ID.match(profile_id or ""))


def _clean_list(values) -> list[str]:
    cleaned = []
    for value in values or []:
        text = " ".join(str(value).split())[:MAX_TEXT]
        if text and text.lower() not in (c.lower() for c in cleaned):
            cleaned.append(text)
    return cleaned[:MAX_PREFERENCES]


def _profile(row) -> dict:
    return {
        "id": row["id"],
        "display_name": row["display_name"],
        "m3_user_id": row["m3_user_id"],
        "authors": json.loads(row["authors"]),
        "keywords": json.loads(row["keywords"]),
        "created_at": row["created_at"],
    }


def create_profile(display_name: str | None = None) -> dict:
    profile_id = uuid.uuid4().hex
    name = " ".join((display_name or "").split())[:MAX_TEXT] or None
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO profiles (id, display_name, created_at) "
            "VALUES (?, ?, ?)", (profile_id, name, _now()))
    return get_profile(profile_id)


def get_profile(profile_id: str) -> dict | None:
    if not valid_profile_id(profile_id):
        return None
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
    return _profile(row) if row else None


def update_profile(profile_id: str, *, display_name=None, set_name=False,
                   m3_user_id=None, set_m3=False,
                   authors=None, keywords=None) -> dict | None:
    if get_profile(profile_id) is None:
        return None
    sets, args = [], []
    if set_name:
        sets.append("display_name = ?")
        args.append(" ".join((display_name or "").split())[:MAX_TEXT] or None)
    if set_m3:
        sets.append("m3_user_id = ?")
        args.append(m3_user_id)
    if authors is not None:
        sets.append("authors = ?")
        args.append(json.dumps(_clean_list(authors), ensure_ascii=False))
    if keywords is not None:
        sets.append("keywords = ?")
        args.append(json.dumps(_clean_list(keywords), ensure_ascii=False))
    if sets:
        with closing(_connect()) as conn, conn:
            conn.execute(
                f"UPDATE profiles SET {', '.join(sets)} WHERE id = ?",
                (*args, profile_id))
    return get_profile(profile_id)


def delete_profile(profile_id: str) -> bool:
    if not valid_profile_id(profile_id):
        return False
    with closing(_connect()) as conn, conn:
        return conn.execute(
            "DELETE FROM profiles WHERE id = ?", (profile_id,)).rowcount > 0


def add_favorite(profile_id: str, isbn: str) -> None:
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT OR IGNORE INTO favorites VALUES (?, ?, ?)",
            (profile_id, isbn, _now()))


def remove_favorite(profile_id: str, isbn: str) -> bool:
    with closing(_connect()) as conn, conn:
        return conn.execute(
            "DELETE FROM favorites WHERE profile_id = ? AND isbn = ?",
            (profile_id, isbn)).rowcount > 0


def list_favorites(profile_id: str) -> list[str]:
    with closing(_connect()) as conn:
        return [r["isbn"] for r in conn.execute(
            "SELECT isbn FROM favorites WHERE profile_id = ? "
            "ORDER BY created_at DESC, isbn", (profile_id,))]


def set_rating(profile_id: str, isbn: str, rating: int) -> None:
    if not 1 <= int(rating) <= 5:
        raise ValueError("rating must be between 1 and 5")
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO ratings VALUES (?, ?, ?, ?) "
            "ON CONFLICT(profile_id, isbn) DO UPDATE SET "
            "rating = excluded.rating, updated_at = excluded.updated_at",
            (profile_id, isbn, int(rating), _now()))


def remove_rating(profile_id: str, isbn: str) -> bool:
    with closing(_connect()) as conn, conn:
        return conn.execute(
            "DELETE FROM ratings WHERE profile_id = ? AND isbn = ?",
            (profile_id, isbn)).rowcount > 0


def list_ratings(profile_id: str) -> dict[str, int]:
    with closing(_connect()) as conn:
        return {r["isbn"]: r["rating"] for r in conn.execute(
            "SELECT isbn, rating FROM ratings WHERE profile_id = ? "
            "ORDER BY updated_at DESC", (profile_id,))}


SHELF_STATUSES = ("to_read", "reading", "finished")


def set_shelf(profile_id: str, isbn: str, status: str) -> None:
    if status not in SHELF_STATUSES:
        raise ValueError("invalid shelf status")
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO shelf VALUES (?, ?, ?, ?) "
            "ON CONFLICT(profile_id, isbn) DO UPDATE SET "
            "status = excluded.status, updated_at = excluded.updated_at",
            (profile_id, isbn, status, _now()))


def remove_shelf(profile_id: str, isbn: str) -> bool:
    with closing(_connect()) as conn, conn:
        return conn.execute(
            "DELETE FROM shelf WHERE profile_id = ? AND isbn = ?",
            (profile_id, isbn)).rowcount > 0


def list_shelf(profile_id: str) -> dict[str, str]:
    with closing(_connect()) as conn:
        return {r["isbn"]: r["status"] for r in conn.execute(
            "SELECT isbn, status FROM shelf WHERE profile_id = ? "
            "ORDER BY updated_at DESC", (profile_id,))}
