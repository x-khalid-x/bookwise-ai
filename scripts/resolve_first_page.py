"""Resolve covers for the books of a catalog page (default: Explore page 1).

Only books whose Open Library cover is missing go through the resolver
(cache reused; stale NOT_FOUND from the ISBN-only strategy are retried).
Usage: python -m scripts.resolve_first_page [--page 1] [--page-size 12]
"""

import argparse
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.services import cover_service  # noqa: E402
from backend.app.services.catalog_service import list_books  # noqa: E402
from backend.app.services.isbn_utils import open_library_cover_url  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--page", type=int, default=1)
    parser.add_argument("--page-size", type=int, default=12)
    parser.add_argument("--force", action="store_true",
                        help="re-evaluate cached results (human decisions are kept)")
    args = parser.parse_args()

    books = list_books(page=args.page, page_size=args.page_size)["items"]
    with httpx.Client(timeout=cover_service.TIMEOUT) as client:
        for book in books:
            url = open_library_cover_url(book["isbn"], "M")
            ol = "INVALID"
            if url:
                try:
                    code = client.head(url, follow_redirects=True).status_code
                    ol = {200: "AVAILABLE", 404: "MISSING"}.get(code, f"HTTP{code}")
                except httpx.HTTPError:
                    ol = "ERROR"
            line = f'{book["isbn"]:11} OL={ol:9} {book["title"][:42]:42}'
            if ol != "AVAILABLE":
                res = cover_service.resolve_cover(
                    book["isbn"], book["title"], client, force=args.force,
                    author=book["author"], publisher=book["publisher"])
                row = cover_service.get_cached(res["isbn"]) or {}
                line += (f' -> {res["status"]} {res["match_type"] or "-"}'
                         f' validation={res["validation"]} reason={row.get("validation_reason")} '
                         f'"{row.get("matched_title") or ""}" '
                         f'{row.get("matched_authors") or ""}')
            print(line)


if __name__ == "__main__":
    main()
