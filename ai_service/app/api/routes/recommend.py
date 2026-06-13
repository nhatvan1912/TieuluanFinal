"""
Recommendation endpoint.
Implements Section 3.8.1: Recommendation List.

API: GET /recommend?user_id=1
Output: [101, 102, 205]
"""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from typing import Optional, Literal
from app.models.schemas import RecommendationResponse, SimpleRecommendationResponse
from app.services.recommendation import RecommendationService
from app.api.dependencies import verify_token

router = APIRouter(prefix="/recommend", tags=["Recommendation"])


@router.get(
    "",
    summary="Get Product Recommendations",
    description=(
        "Get personalized product recommendations using the hybrid AI model "
        "(LSTM + Knowledge Graph + RAG). "
        "Section 3.8.1: Recommendation List.\n\n"
        "Use `format=simple` to get output matching the textbook format: "
        '`{"user_id": 1, "product_ids": [101, 102, 205]}`'
    ),
)
async def get_recommendations(
    user_id: int = Query(..., description="User ID to get recommendations for"),
    limit: int = Query(default=10, ge=1, le=50, description="Number of recommendations"),
    category_id: Optional[int] = Query(default=None, description="Filter by category"),
    format: Literal["detailed", "simple"] = Query(
        default="detailed",
        description="Response format: 'detailed' (full scores) or 'simple' (IDs only, Section 3.8.1)",
    ),
    token_data: dict = Depends(verify_token),
):
    """
    Get product recommendations for a user.

    Uses hybrid model (Section 3.7):
        final_score = w1 * lstm + w2 * graph + w3 * rag

    Use cases (Section 3.8.1):
        - When user searches
        - When user adds to cart
        - Homepage personalization

    Response formats:
        - `format=detailed`: Full response with scores and sources
        - `format=simple`: `{"user_id": 1, "product_ids": [101, 102, 205]}`
          Matches Section 3.8.1 output specification exactly.

    When integrated with ecom-final:
        - Called by gateway for homepage recommendations
        - Called by product-service for "similar products"
        - Called by cart-service for "you might also like"
    """
    result = RecommendationService.get_recommendations(
        user_id=user_id,
        limit=limit,
        category_id=category_id,
    )

    if format == "simple":
        # Section 3.8.1 exact output: [101, 102, 205]
        return SimpleRecommendationResponse(
            user_id=user_id,
            product_ids=[r.product_id for r in result.recommendations],
        )

    return result
