"""Popular books and content-similar books."""

from fastapi import APIRouter, HTTPException, Path, Query

from backend.app.concurrency import heavy
from backend.app.schemas.discovery import DiscoveryResponse, SimilarResponse
from backend.app.services import catalog_service, discovery_service

router = APIRouter(tags=["Discovery"])


@router.get("/api/recommendations/popular", response_model=DiscoveryResponse)
def popular_books(
    top_k: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0, le=5000),
):
    """Most popular books (M0 ranking), explained by their M0 rank."""
    with heavy():
        return discovery_service.popular(top_k=top_k, offset=offset)


@router.get("/api/books/{isbn}/similar", response_model=SimilarResponse)
def similar_books(
    isbn: str = Path(min_length=3, max_length=20),
    top_k: int = Query(default=10, ge=1, le=30),
):
    """Books closest in content to a given book (M1 TF-IDF cosine)."""
    result = None
    if catalog_service.get_book(isbn) is not None:
        with heavy():
            result = discovery_service.similar_books(isbn, top_k=top_k)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Book not available in the recommendation engine",
        )
    return result
