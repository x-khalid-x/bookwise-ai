"""Cover resolution endpoint."""

from fastapi import APIRouter, HTTPException

from backend.app.services.catalog_service import get_book
from backend.app.services.cover_service import resolve_cover
from backend.app.services.isbn_utils import normalize_isbn

router = APIRouter(prefix="/api/covers", tags=["Covers"])


@router.get("/{isbn}")
def book_cover(isbn: str):
    """Resolve an alternative cover (cached; provider errors never fail)."""
    if normalize_isbn(isbn) is None:
        raise HTTPException(status_code=422, detail="Invalid ISBN")
    # Catalog keys may carry a lower-case x; look up as-is, then both cases.
    book = get_book(isbn) or get_book(isbn[:-1] + isbn[-1].swapcase())
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return resolve_cover(isbn, book["title"], author=book["author"],
                         publisher=book["publisher"])
