"""
Pydantic schemas for AI Service API request/response models.
These schemas define the contract between AI Service and other
microservices in the ecom-final system.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum


# ──────────────────────────────────────────────
# User Behavior (Section 3.3)
# ──────────────────────────────────────────────

class ActionType(str, Enum):
    """User action types for behavior tracking."""
    VIEW = "view"
    CLICK = "click"
    SEARCH = "search"
    ADD_TO_CART = "add_to_cart"
    PURCHASE = "purchase"


class BehaviorInput(BaseModel):
    """Input schema for recording user behavior.
    Maps to Section 3.3.1: user_id, product_id, action, timestamp
    """
    user_id: int = Field(..., description="ID of the user")
    product_id: int = Field(..., description="ID of the product interacted with")
    action: ActionType = Field(..., description="Type of user action")
    timestamp: Optional[datetime] = Field(
        default=None,
        description="When the action occurred (auto-filled if not provided)"
    )
    # Additional context for richer recommendations
    search_query: Optional[str] = Field(
        default=None,
        description="Search query if action is 'search'"
    )
    category_id: Optional[int] = Field(
        default=None,
        description="Category context for the action"
    )


class BehaviorResponse(BaseModel):
    """Response after recording a behavior event."""
    status: str = "recorded"
    message: str = "Behavior event recorded successfully"


# ──────────────────────────────────────────────
# Recommendation (Section 3.8.1)
# ──────────────────────────────────────────────

class RecommendationRequest(BaseModel):
    """Query parameters for recommendation endpoint."""
    user_id: int = Field(..., description="User ID to get recommendations for")
    limit: int = Field(default=10, ge=1, le=50, description="Number of recommendations")
    category_id: Optional[int] = Field(
        default=None,
        description="Filter recommendations by category"
    )


class ProductScore(BaseModel):
    """A recommended product with its confidence score."""
    product_id: int
    score: float = Field(..., ge=0.0, le=1.0)
    source: str = Field(
        ...,
        description="Which model contributed most: lstm, graph, or rag"
    )


class RecommendationResponse(BaseModel):
    """Response containing recommended products.
    Maps to Section 3.8.1: Output [101, 102, 205]
    """
    user_id: int
    recommendations: List[ProductScore]
    model_used: str = Field(
        default="hybrid",
        description="Model strategy: hybrid, lstm, graph, or rag"
    )


class SimpleRecommendationResponse(BaseModel):
    """Simplified response matching Section 3.8.1 output format exactly.
    Output: [101, 102, 205]
    """
    user_id: int
    product_ids: List[int] = Field(
        ..., description="List of recommended product IDs"
    )


# ──────────────────────────────────────────────
# Chatbot (Section 3.8.2)
# ──────────────────────────────────────────────

class ChatbotRequest(BaseModel):
    """Input for chatbot consultation.
    Maps to Section 3.8.2: Input "tôi cần laptop giá rẻ"
    """
    message: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="User's consultation message"
    )
    user_id: Optional[int] = Field(
        default=None,
        description="User ID for personalized responses"
    )
    conversation_id: Optional[str] = Field(
        default=None,
        description="Conversation ID for multi-turn context"
    )


class RetrievedProduct(BaseModel):
    """A product retrieved during RAG pipeline."""
    product_id: int
    name: str
    price: Optional[float] = None
    description: Optional[str] = None
    similarity_score: float


class ChatbotResponse(BaseModel):
    """Response from the chatbot.
    Maps to Section 3.8.2: Output "Bạn có thể tham khảo Laptop XYZ..."
    """
    response: str = Field(..., description="Generated response text")
    retrieved_products: List[RetrievedProduct] = Field(
        default=[],
        description="Products found relevant to the query"
    )
    intent: Optional[str] = Field(
        default=None,
        description="Detected user intent"
    )
    conversation_id: Optional[str] = None


# ──────────────────────────────────────────────
# Health Check
# ──────────────────────────────────────────────

class HealthResponse(BaseModel):
    """Health check response for gateway integration."""
    service: str = "ai-service"
    status: str = "healthy"
    components: dict = Field(
        default={},
        description="Status of each AI component"
    )


# ──────────────────────────────────────────────
# Product (for inter-service communication)
# ──────────────────────────────────────────────

class ProductInfo(BaseModel):
    """Product information received from product-service."""
    id: int
    name: str
    price: float
    description: Optional[str] = None
    category_id: Optional[int] = None
    stock: Optional[int] = None
