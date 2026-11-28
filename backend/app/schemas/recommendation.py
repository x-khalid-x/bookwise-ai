"""Pydantic schemas for M3 recommendations."""

from pydantic import BaseModel, Field, ConfigDict

from backend.app.schemas.discovery import Explanation


class RecommendationItem(BaseModel):
    """One book recommended by the M3 engine."""

    model_config = ConfigDict(
        extra="forbid"
    )

    isbn: str = Field(min_length=1)
    title: str
    author: str
    publisher: str

    score: float = Field(allow_inf_nan=False)
    source: str

    rank_m1: int | None = None
    rank_m2: int | None = None

    cover_url: str | None = None
    cover_large_url: str | None = None

    explanation: Explanation | None = None


class RecommendationResponse(BaseModel):
    """Complete recommendation API response."""

    model_config = ConfigDict(
        extra="forbid"
    )

    user_id: int
    top_k: int = Field(ge=1, le=100)
    count: int = Field(ge=0)

    items: list[RecommendationItem]
