"""Book catalog endpoints."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from backend.app.schemas.book import Book, BookPage
from backend.app.services.catalog_service import (
    get_book,
    list_books,
)

router = APIRouter(
    prefix="/api/books",
    tags=["Books"],
)


@router.get("", response_model=BookPage)
def browse_books(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    q: str | None = Query(default=None, max_length=200),
    sort: Literal["relevance", "title", "author"] = Query(
        default="relevance",
        description="relevance (default), title or author",
    ),
    author: str | None = Query(
        default=None, max_length=100,
        description="Only books whose author contains this text",
    ),
):
    """Browse or search the book catalog."""
    return list_books(
        page=page,
        page_size=page_size,
        query=q.strip() if q else None,
        sort=sort,
        author=author,
    )


@router.get("/{isbn}", response_model=Book)
def book_details(isbn: str):
    """Retrieve a book by its ISBN."""
    book = get_book(isbn)

    if book is None:
        raise HTTPException(
            status_code=404,
            detail="Book not found",
        )

    return book
