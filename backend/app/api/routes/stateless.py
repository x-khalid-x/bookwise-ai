"""Stateless endpoints for the public cloud demo.

The profile (favorites, ratings, preferences) stays in the reader's browser
and is sent with the request: nothing is stored on the server, so it works on
hosts with an ephemeral disk and exposes no unauthenticated write route.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.concurrency import heavy
from backend.app.schemas.book import Book
from backend.app.schemas.discovery import DiscoveryResponse
from backend.app.services import catalog_service, discovery_service

router = APIRouter(tags=["Stateless profile"])

ISBN_MAX = 20


class ProfileTastes(BaseModel):
    model_config = ConfigDict(extra="forbid")

    favorites: list[str] = Field(default_factory=list, max_length=200)
    ratings: dict[str, int] = Field(default_factory=dict)
    authors: list[str] = Field(default_factory=list, max_length=10)
    keywords: list[str] = Field(default_factory=list, max_length=10)
    top_k: int = Field(default=12, ge=1, le=50)

    @field_validator("favorites")
    @classmethod
    def _favorites(cls, values):
        if any(not 3 <= len(v) <= ISBN_MAX for v in values):
            raise ValueError("invalid ISBN")
        return values

    @field_validator("ratings")
    @classmethod
    def _ratings(cls, values):
        if len(values) > 500:
            raise ValueError("too many ratings")
        for isbn, rating in values.items():
            if not 3 <= len(isbn) <= ISBN_MAX or not 1 <= rating <= 5:
                raise ValueError("invalid rating")
        return values

    @field_validator("authors", "keywords")
    @classmethod
    def _texts(cls, values):
        return [" ".join(v.split())[:80] for v in values if v.strip()]


class Lookup(BaseModel):
    model_config = ConfigDict(extra="forbid")

    isbns: list[str] = Field(max_length=200)

    @field_validator("isbns")
    @classmethod
    def _isbns(cls, values):
        if any(not 3 <= len(v) <= ISBN_MAX for v in values):
            raise ValueError("invalid ISBN")
        return values


@router.post("/api/recommendations/for-profile",
             response_model=DiscoveryResponse)
def recommendations_for_profile(body: ProfileTastes):
    """Suggestions from tastes sent by the client (nothing is stored)."""
    with heavy():
        return discovery_service.personalised(
            body.favorites, body.ratings, body.authors, body.keywords,
            body.top_k)


@router.post("/api/books/lookup", response_model=list[Book])
def lookup_books(body: Lookup):
    """Catalogue entries for several ISBNs, in the requested order."""
    books = catalog_service.get_books(body.isbns)
    ordered = list(dict.fromkeys(body.isbns))
    if not ordered:
        raise HTTPException(status_code=422, detail="No ISBN given")
    return [books[i] for i in ordered if i in books]
