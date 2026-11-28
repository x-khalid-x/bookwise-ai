"""M3 recommendation API endpoints."""

import os

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from backend.app.schemas.recommendation import (
    RecommendationResponse,
)

from backend.app.services.discovery_service import m3_explanation
from backend.app.services.recommendation_service import (
    get_recommendations,
)


def dataset_users_enabled() -> None:
    """Public deployment: visitors cannot query dataset users directly."""
    if os.getenv("BOOKWISE_ENV", "").lower() == "production":
        raise HTTPException(status_code=404, detail="Not found")


router = APIRouter(
    prefix="/api/recommendations",
    tags=["Recommendations"],
    dependencies=[Depends(dataset_users_enabled)],
)


@router.get(
    "/{user_id}",
    response_model=RecommendationResponse,
)
def recommend_for_user(
    user_id: int = Path(
        description="Known training user identifier"
    ),
    top_k: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Number of recommendations",
    ),
):
    """Return detailed recommendations from M3."""

    try:
        result = get_recommendations(
            user_id=user_id,
            top_k=top_k,
        )
        for item in result["items"]:
            item["explanation"] = m3_explanation(
                item["source"], item["rank_m1"], item["rank_m2"]
            )
        return result

    except ValueError as error:

        message = str(error)

        if "Utilisateur inconnu du Train" in message:
            raise HTTPException(
                status_code=404,
                detail="Unknown user ID",
            ) from error

        raise HTTPException(
            status_code=422,
            detail=message,
        ) from error
