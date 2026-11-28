"""Local anonymous profiles: preferences, favorites, ratings, personalised
recommendations."""

import os

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response

from backend.app.schemas.discovery import (
    DiscoveryResponse,
    LibraryItem,
    Preferences,
    ProfileCreate,
    ProfileOut,
    ProfilePatch,
    RatingIn,
    ShelfIn,
)
from backend.app.services import catalog_service, discovery_service
from backend.app.services import user_service as users

def server_profiles_enabled() -> None:
    """Public cloud demo: profiles live in the browser, no server writes."""
    if os.getenv("PROFILE_STORAGE", "server") == "browser":
        raise HTTPException(status_code=404, detail="Not found")


router = APIRouter(prefix="/api/profiles", tags=["Profiles"],
                   dependencies=[Depends(server_profiles_enabled)])

PID = Path(min_length=32, max_length=32, description="Profile id")
ISBN = Path(min_length=3, max_length=20)


def _require(profile_id: str) -> dict:
    profile = users.get_profile(profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


def _out(profile: dict) -> dict:
    pid = profile["id"]
    return {**profile,
            "favorites_count": len(users.list_favorites(pid)),
            "ratings_count": len(users.list_ratings(pid)),
            "shelf_count": len(users.list_shelf(pid))}


def _require_book(isbn: str) -> None:
    if catalog_service.get_book(isbn) is None:
        raise HTTPException(status_code=404, detail="Book not found")


@router.post("", response_model=ProfileOut, status_code=201)
def create_profile(body: ProfileCreate):
    return _out(users.create_profile(body.display_name))


@router.get("/{profile_id}", response_model=ProfileOut)
def read_profile(profile_id: str = PID):
    return _out(_require(profile_id))


@router.patch("/{profile_id}", response_model=ProfileOut)
def patch_profile(body: ProfilePatch, profile_id: str = PID):
    _require(profile_id)
    fields = body.model_fields_set
    if body.m3_user_id is not None and \
            not discovery_service.is_known_m3_user(body.m3_user_id):
        raise HTTPException(status_code=422, detail="Unknown M3 user id")
    updated = users.update_profile(
        profile_id,
        display_name=body.display_name,
        set_name="display_name" in fields,
        m3_user_id=body.m3_user_id,
        set_m3="m3_user_id" in fields,
    )
    return _out(updated)


@router.delete("/{profile_id}", status_code=204)
def delete_profile(profile_id: str = PID):
    _require(profile_id)
    users.delete_profile(profile_id)
    return Response(status_code=204)


@router.put("/{profile_id}/preferences", response_model=ProfileOut)
def put_preferences(body: Preferences, profile_id: str = PID):
    _require(profile_id)
    return _out(users.update_profile(
        profile_id, authors=body.authors, keywords=body.keywords))


def _library(profile_id: str) -> list[dict]:
    favorites = users.list_favorites(profile_id)
    ratings = users.list_ratings(profile_id)
    shelf = users.list_shelf(profile_id)
    order = list(dict.fromkeys([*shelf, *favorites, *ratings]))
    books = catalog_service.get_books(order)
    return [{**books[i], "rating": ratings.get(i),
             "favorite": i in favorites, "status": shelf.get(i)}
            for i in order if i in books]


@router.get("/{profile_id}/library", response_model=list[LibraryItem])
def library(profile_id: str = PID):
    """Favorites and rated books of the profile."""
    _require(profile_id)
    return _library(profile_id)


@router.put("/{profile_id}/favorites/{isbn}", status_code=204)
def add_favorite(profile_id: str = PID, isbn: str = ISBN):
    _require(profile_id)
    _require_book(isbn)
    users.add_favorite(profile_id, isbn)
    return Response(status_code=204)


@router.delete("/{profile_id}/favorites/{isbn}", status_code=204)
def remove_favorite(profile_id: str = PID, isbn: str = ISBN):
    _require(profile_id)
    users.remove_favorite(profile_id, isbn)
    return Response(status_code=204)


@router.put("/{profile_id}/shelf/{isbn}", status_code=204)
def put_shelf(body: ShelfIn, profile_id: str = PID, isbn: str = ISBN):
    _require(profile_id)
    _require_book(isbn)
    users.set_shelf(profile_id, isbn, body.status)
    return Response(status_code=204)


@router.delete("/{profile_id}/shelf/{isbn}", status_code=204)
def delete_shelf(profile_id: str = PID, isbn: str = ISBN):
    _require(profile_id)
    users.remove_shelf(profile_id, isbn)
    return Response(status_code=204)


@router.put("/{profile_id}/ratings/{isbn}", status_code=204)
def put_rating(body: RatingIn, profile_id: str = PID, isbn: str = ISBN):
    _require(profile_id)
    _require_book(isbn)
    users.set_rating(profile_id, isbn, body.rating)
    return Response(status_code=204)


@router.delete("/{profile_id}/ratings/{isbn}", status_code=204)
def delete_rating(profile_id: str = PID, isbn: str = ISBN):
    _require(profile_id)
    users.remove_rating(profile_id, isbn)
    return Response(status_code=204)


@router.get("/{profile_id}/recommendations",
            response_model=DiscoveryResponse)
def profile_recommendations(
    profile_id: str = PID,
    top_k: int = Query(default=10, ge=1, le=50),
):
    """Recommendations for a profile, with the strategy always named.

    1. profile linked to a known M3 user -> real M3 engine;
    2. otherwise, favorites/ratings/preferences -> content similarity
       (M1 TF-IDF, not part of M3);
    3. otherwise -> popular books (M0).
    """
    profile = _require(profile_id)

    if profile["m3_user_id"] is not None:
        result = discovery_service.m3_recommendations(
            profile["m3_user_id"], top_k)
        return {**result, "strategy_label": "Choisi pour vous"}

    return discovery_service.personalised(
        users.list_favorites(profile_id), users.list_ratings(profile_id),
        profile["authors"], profile["keywords"], top_k)
