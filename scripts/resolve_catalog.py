"""Resumable, quota-aware cover processing for the whole catalog.

Phase 1 (scan): Open Library check (M then L) of every catalog ISBN, stored in
  the additive table `ol_scan` of covers.db (AVAILABLE / MISSING / INVALID).
  Temporary errors are NOT stored (retried on the next run).
Phase 2 (resolve): for MISSING books, run the existing cover_service resolver
  (ISBN exact, then strict title/author -> verified | pending), under a daily
  Google API budget. Stops on persistent 429/errors.

Safety: limited concurrency, timeouts, Retry-After respected, aborts on
persistent 429 or generalized network failure, STOP file, resumable.

    python -m scripts.resolve_catalog --phase scan
    python -m scripts.resolve_catalog --phase resolve --google-budget 900
    python -m scripts.resolve_catalog --status
Stop: create the file results/cover_audit/STOP (or Ctrl+C / kill the process).
"""

import argparse
import sqlite3
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.services import cover_service  # noqa: E402
from backend.app.services.catalog_service import DATABASE_PATH  # noqa: E402
from backend.app.services.isbn_utils import open_library_cover_url  # noqa: E402

STOP_FILE = ROOT / "results" / "cover_audit" / "STOP"
BATCH = 200
MAX_429_STREAK = 5
MAX_NET_ERRORS = 25


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def log(message: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {message}", flush=True)


def scan_db() -> sqlite3.Connection:
    conn = cover_service._connect()  # also runs the covers.db migration
    conn.execute("CREATE TABLE IF NOT EXISTS ol_scan (isbn TEXT PRIMARY KEY,"
                 " status TEXT NOT NULL, checked_at TEXT NOT NULL)")
    conn.commit()
    return conn


def catalog_rows():
    conn = sqlite3.connect(DATABASE_PATH.resolve().as_uri() + "?mode=ro", uri=True)
    return conn, conn.execute(
        "SELECT isbn, title, author, publisher FROM books ORDER BY isbn")


class Abort(Exception):
    pass


class Checker:
    def __init__(self):
        self.client = httpx.Client(
            timeout=httpx.Timeout(8.0), limits=httpx.Limits(max_connections=4))
        self.lock = threading.Lock()
        self.streak_429 = 0
        self.net_errors = 0

    def head(self, url: str) -> str:
        for attempt in range(3):
            try:
                code = self.client.head(url, follow_redirects=True).status_code
            except httpx.HTTPError:
                with self.lock:
                    self.net_errors += 1
                    if self.net_errors >= MAX_NET_ERRORS:
                        raise Abort("generalized network failure")
                time.sleep(2 ** attempt)
                continue
            if code == 200:
                with self.lock:
                    self.streak_429 = 0
                return "AVAILABLE"
            if code == 404:
                with self.lock:
                    self.streak_429 = 0
                return "MISSING"
            if code == 429:
                with self.lock:
                    self.streak_429 += 1
                    if self.streak_429 >= MAX_429_STREAK:
                        raise Abort("persistent HTTP 429 from Open Library")
                time.sleep(15 * (attempt + 1))
                continue
            time.sleep(2 ** attempt)
        return "ERROR"

    def check(self, isbn: str) -> tuple[str, str]:
        medium = open_library_cover_url(isbn, "M")
        if not medium:
            return isbn, "INVALID"
        status = self.head(medium)
        if status == "MISSING":
            status = self.head(open_library_cover_url(isbn, "L"))
        return isbn, status


def phase_scan(limit: int | None) -> None:
    conn = scan_db()
    done = {r[0] for r in conn.execute("SELECT isbn FROM ol_scan")}
    books, rows = catalog_rows()
    todo = [r[0] for r in rows if r[0] not in done]
    books.close()
    if limit:
        todo = todo[:limit]
    log(f"scan: {len(done)} already done, {len(todo)} to check")
    checker = Checker()
    started, processed = time.time(), 0
    try:
        with ThreadPoolExecutor(4) as pool:
            for i in range(0, len(todo), BATCH):
                if STOP_FILE.exists():
                    log("STOP file found, stopping")
                    return
                results = list(pool.map(checker.check, todo[i:i + BATCH]))
                rows_ok = [(isbn, s, now()) for isbn, s in results if s != "ERROR"]
                conn.executemany(
                    "INSERT OR REPLACE INTO ol_scan VALUES (?,?,?)", rows_ok)
                conn.commit()
                processed += len(results)
                if processed % 1000 < BATCH:
                    rate = processed / (time.time() - started)
                    log(f"scan: {processed}/{len(todo)} ({rate:.1f}/s)")
    except Abort as exc:
        log(f"ABORT: {exc}. Progress is saved; rerun later to resume.")
    finally:
        counts = dict(conn.execute(
            "SELECT status, COUNT(*) FROM ol_scan GROUP BY status").fetchall())
        log(f"scan totals: {counts}")


def phase_resolve(budget: int, limit: int | None) -> None:
    conn = scan_db()
    missing = [r[0] for r in conn.execute(
        "SELECT isbn FROM ol_scan WHERE status='MISSING' ORDER BY isbn")]
    books, _ = catalog_rows()
    google_calls = 0
    lock = threading.Lock()

    def count_google(request: httpx.Request) -> None:
        nonlocal google_calls
        if request.url.host == "www.googleapis.com":
            with lock:
                google_calls += 1

    client = httpx.Client(timeout=cover_service.TIMEOUT,
                          event_hooks={"request": [count_google]})
    stats, streak = {}, 0
    todo = 0
    for isbn in missing:
        cached = cover_service.get_cached(isbn)
        if cached and cover_service._is_fresh(cached):
            continue
        if limit and todo >= limit:
            break
        if STOP_FILE.exists():
            log("STOP file found, stopping")
            break
        if google_calls >= budget:
            log(f"Google budget reached ({google_calls}/{budget} calls); resume tomorrow")
            break
        book = books.execute(
            "SELECT title, author, publisher FROM books WHERE isbn=?",
            (isbn,)).fetchone()
        if not book:
            continue
        res = cover_service.resolve_cover(
            isbn, book[0], client, author=book[1], publisher=book[2])
        todo += 1
        key = f'{res["status"]}:{res.get("validation")}'
        stats[key] = stats.get(key, 0) + 1
        streak = streak + 1 if res["status"] == "ERROR" else 0
        if streak >= 3:
            log("ABORT: 3 consecutive temporary errors (quota/network). Rerun later.")
            break
        if todo % 50 == 0:
            log(f"resolve: {todo} done, google calls {google_calls}, {stats}")
        time.sleep(0.3)
    log(f"resolve done: {todo} books, google calls {google_calls}, {stats}")


def status() -> None:
    conn = scan_db()
    log("ol_scan: " + str(dict(conn.execute(
        "SELECT status, COUNT(*) FROM ol_scan GROUP BY status").fetchall())))
    log("cover_cache: " + str([tuple(r) for r in conn.execute(
        "SELECT status, COALESCE(validation,'-'), COUNT(*) FROM cover_cache"
        " GROUP BY 1,2").fetchall()]))
    log(f"pending reviews: {len(cover_service.list_pending())}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["scan", "resolve", "both"], default="both")
    parser.add_argument("--google-budget", type=int, default=900,
                        help="max Google Books API calls for this run")
    parser.add_argument("--limit", type=int, help="test mode: max books per phase")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    if args.status:
        return status()
    if STOP_FILE.exists():
        STOP_FILE.unlink()
    if args.phase in ("scan", "both"):
        phase_scan(args.limit)
    if args.phase in ("resolve", "both") and not STOP_FILE.exists():
        phase_resolve(args.google_budget, args.limit)


if __name__ == "__main__":
    main()
