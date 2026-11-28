"""Resolve alternative covers for ISBNs the audit flagged as MISSING.

Resumable: results are stored in backend/data/covers.db, and ISBNs with a
fresh cache entry are skipped. The audit CSV is only read, never modified.

Usage (from the repo root):
    python -m scripts.resolve_missing_covers --limit 30
    python -m scripts.resolve_missing_covers --status MISSING --limit 103 --delay 1.0

Stop with Ctrl+C at any time; rerun the same command to resume.
"""

import argparse
import collections
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.services import cover_service  # noqa: E402

AUDIT_CSV = ROOT / "results" / "cover_audit" / "cover_audit_progress.csv"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", default="MISSING",
                        help="audit status to process (never PENDING/UNCERTAIN by default)")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--delay", type=float, default=1.0,
                        help="seconds between books (provider politeness)")
    args = parser.parse_args()

    with AUDIT_CSV.open(encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle)
                if r["final_status"] == args.status]

    counts = collections.Counter()
    done = 0
    try:
        for row in rows:
            if done >= args.limit:
                break
            cached = cover_service.get_cached(row["isbn"])
            if cached and cover_service._is_fresh(cached):
                counts["skipped_cached"] += 1
                continue
            result = cover_service.resolve_cover(row["isbn"], row["title"])
            counts[f'{result["status"]}:{result["source"] or "-"}'] += 1
            print(f'{row["isbn"]} {result["status"]:9} {result["source"] or "-":13} {row["title"][:50]}')
            done += 1
            time.sleep(args.delay)
    except KeyboardInterrupt:
        print("Interrupted - rerun to resume.")
    print(dict(counts))


if __name__ == "__main__":
    main()
