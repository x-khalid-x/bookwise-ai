"""Controlled evaluation of cover availability on a reproducible sample.

- Samples N ISBNs among PENDING rows of the historical audit CSV (read only)
  with a fixed seed.
- Checks Open Library covers (M then L) with limited concurrency, timeouts,
  retries, and strict HTTP 429 handling (Retry-After); aborts the batch on
  persistent rate limiting or generalized network failure.
- For confirmed MISSING ones, uses cover_service (cache reused).
- Writes results to a separate CSV; never modifies the historical CSV,
  books.db or the ML artefacts.

    python -m scripts.evaluate_cover_sample --size 500 --seed 42
"""

import argparse
import collections
import csv
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.services import cover_service  # noqa: E402
from backend.app.services.isbn_utils import open_library_cover_url  # noqa: E402

AUDIT = ROOT / "results" / "cover_audit" / "cover_audit_progress.csv"
WORKERS = 4
MAX_RETRIES = 3
ABORT_AFTER_429 = 5      # persistent rate limiting
ABORT_AFTER_NET = 15     # generalized network failure

stats = collections.Counter()
lock = threading.Lock()
abort = threading.Event()


def count(key: str) -> None:
    with lock:
        stats[key] += 1


def check_url(client: httpx.Client, url: str) -> str:
    """Return AVAILABLE | MISSING | ERROR for one cover URL."""
    for attempt in range(MAX_RETRIES):
        if abort.is_set():
            return "ERROR"
        try:
            resp = client.head(url, follow_redirects=True)
            count("req_openlibrary")
        except httpx.HTTPError:
            count("req_openlibrary")
            count("net_errors")
            if stats["net_errors"] >= ABORT_AFTER_NET:
                abort.set()
            time.sleep(2 ** attempt)
            continue
        if resp.status_code == 200:
            return "AVAILABLE"
        if resp.status_code == 404:
            return "MISSING"
        if resp.status_code == 429:
            count("http_429")
            if stats["http_429"] >= ABORT_AFTER_429:
                abort.set()
            wait = resp.headers.get("Retry-After", "")
            time.sleep(min(int(wait) if wait.isdigit() else 5 * 2 ** attempt, 60))
            continue
        count(f"http_{resp.status_code}")
        time.sleep(2 ** attempt)
    return "ERROR"


def audit_one(client: httpx.Client, row: dict) -> dict:
    # Canonical ISBN (upper-case X); invalid ISBNs/ASINs cannot be checked.
    std_url = open_library_cover_url(row["isbn"], "M")
    large_url = open_library_cover_url(row["isbn"], "L")
    if not std_url:
        return {"isbn": row["isbn"], "title": row["title"], "open_library": "INVALID"}
    status = check_url(client, std_url)
    if status == "MISSING":
        status = check_url(client, large_url)
    return {"isbn": row["isbn"], "title": row["title"], "open_library": status}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=str(
        ROOT / "results" / "cover_audit" / "sample_500_seed42.csv"))
    args = parser.parse_args()

    with AUDIT.open(encoding="utf-8", newline="") as handle:
        pending = sorted(
            (r for r in csv.DictReader(handle) if r["final_status"] == "PENDING"),
            key=lambda r: r["isbn"],
        )
    sample = random.Random(args.seed).sample(pending, args.size)
    print(f"{len(pending)} PENDING, sample={len(sample)}, seed={args.seed}")

    t0 = time.time()
    client = httpx.Client(
        timeout=httpx.Timeout(8.0),
        limits=httpx.Limits(max_connections=WORKERS),
    )
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda r: audit_one(client, r), sample))
    t_ol = time.time() - t0

    # Phase 2: alternative resolution for confirmed MISSING only.
    t1 = time.time()
    alt_client = httpx.Client(
        timeout=cover_service.TIMEOUT,
        event_hooks={"request": [
            lambda req: count(
                "req_google" if req.url.host == "www.googleapis.com"
                else "req_openlibrary_alt")
        ]},
    )
    for res in results:
        res.update(alt_status="", alt_source="", alt_url="", matched_title="")
        if res["open_library"] != "MISSING":
            continue
        if abort.is_set() or stats["http_429_alt"] >= ABORT_AFTER_429:
            res["alt_status"] = "NOT_RUN"
            continue
        was_cached = cover_service.get_cached(res["isbn"])
        out = cover_service.resolve_cover(res["isbn"], res["title"], alt_client)
        if was_cached and cover_service._is_fresh(was_cached):
            count("alt_cache_hits")
        res["alt_status"] = out["status"]
        res["alt_source"] = out["source"] or ""
        res["alt_url"] = out["url"] or ""
        row = cover_service.get_cached(res["isbn"]) or {}
        res["matched_title"] = row.get("matched_title") or ""
        if out["status"] == "ERROR":
            count("alt_errors")
            if stats["alt_errors"] >= ABORT_AFTER_429:
                stats["http_429_alt"] = ABORT_AFTER_429  # stop the batch
        time.sleep(0.3)
    t_alt = time.time() - t1

    fields = ["isbn", "title", "open_library", "alt_status", "alt_source",
              "alt_url", "matched_title"]
    with open(args.out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    print("OL:", dict(collections.Counter(r["open_library"] for r in results)))
    print("ALT:", dict(collections.Counter(
        f'{r["alt_status"]}:{r["alt_source"]}' for r in results if r["alt_status"])))
    print("stats:", dict(stats), f"| OL {t_ol:.0f}s, alt {t_alt:.0f}s | aborted={abort.is_set()}")


if __name__ == "__main__":
    main()
