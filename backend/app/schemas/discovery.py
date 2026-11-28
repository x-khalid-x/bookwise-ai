"""Schemas for discovery, profiles and personalised recommendations."""

from pydantic import BaseModel, ConfigDict, Field


class Explanation(BaseModel):
    kind: str
    exact: bool = Field(
        description="True when the text restates values the engine "
                    "actually computed (no invented justification).")
    method: str
    text: str
    details: dict = Field(default_factory=dict)


class DiscoveryItem(BaseModel):
    isbn: str
    title: str
    author: str
    publisher: str
    cover_url: str | None = None
    cover_large_url: str | None = None
    score: float | None = Field(
        default=None, allow_inf_nan=False,
        description="Similarity or fusion score; not a probability.")
    explanation: Explanation | None = None


class DiscoveryResponse(BaseModel):
    strategy: str
    strategy_label: str
    note: str | None = None
    total: int | None = None
    items: list[DiscoveryItem]


class SimilarResponse(BaseModel):
    isbn: str
    method: str
    items: list[DiscoveryItem]


class ProfileCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str | None = Field(default=None, max_length=80)


class ProfilePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str | None = Field(default=None, max_length=80)
    m3_user_id: int | None = Field(
        default=None,
        description="Optional Book-Crossing user id known to M3 "
                    "(demonstration of the real engine).")


class Preferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    authors: list[str] = Field(default_factory=list, max_length=10)
    keywords: list[str] = Field(default_factory=list, max_length=10)


class ProfileOut(BaseModel):
    id: str
    display_name: str | None = None
    m3_user_id: int | None = None
    authors: list[str]
    keywords: list[str]
    created_at: str
    favorites_count: int = 0
    ratings_count: int = 0
    shelf_count: int = 0


class RatingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rating: int = Field(ge=1, le=5)


class LibraryItem(BaseModel):
    isbn: str
    title: str
    author: str
    publisher: str
    cover_url: str | None = None
    cover_large_url: str | None = None
    rating: int | None = None
    favorite: bool = False
    status: str | None = Field(
        default=None, description="to_read | reading | finished")


class ShelfIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern="^(to_read|reading|finished)$")
