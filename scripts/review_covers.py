"""Human review of title/author cover matches (validation workflow).

    python -m scripts.review_covers list
    python -m scripts.review_covers approve 0001047973 [...]
    python -m scripts.review_covers reject  0001047973 [...]

Only PENDING matches can be decided. Approved covers become `verified`
(served to the UI); rejected ones become NOT_FOUND (generated cover).
Human decisions are never overwritten by automatic re-resolution.
"""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.services import cover_service  # noqa: E402
from backend.app.services.catalog_service import DATABASE_PATH  # noqa: E402


def main() -> None:
    action, isbns = (sys.argv[1] if len(sys.argv) > 1 else "list"), sys.argv[2:]
    if action == "list":
        with closing(sqlite3.connect(
                DATABASE_PATH.resolve().as_uri() + "?mode=ro", uri=True)) as books:
            for row in cover_service.list_pending():
                catalog = books.execute(
                    "SELECT title, author, publisher FROM books WHERE isbn=?",
                    (row["isbn"],)).fetchone() or ("?", "?", "?")
                print(f'{row["isbn"]}\n  catalogue: {catalog}\n'
                      f'  google   : {row["matched_title"]!r} / {row["matched_authors"]!r}\n'
                      f'  raisons  : {row["validation_reason"]}\n  image    : {row["url"]}')
        return
    if action not in ("approve", "reject") or not isbns:
        sys.exit(__doc__)
    for isbn in isbns:
        result = cover_service.set_review(isbn, approve=action == "approve")
        print(isbn, "->", result["validation"] if result else "ignored (not pending)")


if __name__ == "__main__":
    main()
