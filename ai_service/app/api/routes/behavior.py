"""
User Behavior tracking endpoint.
Implements Section 3.3: Thu thập dữ liệu.

Receives behavior events from other services (product-service, cart-service)
or directly from the frontend.
"""

from fastapi import APIRouter, Depends
from app.models.schemas import BehaviorInput, BehaviorResponse
from app.services.behavior import BehaviorService
from app.api.dependencies import verify_token

router = APIRouter(prefix="/behavior", tags=["Behavior Tracking"])


@router.post(
    "",
    response_model=BehaviorResponse,
    summary="Record User Behavior",
    description=(
        "Record a user behavior event (view, click, add_to_cart, purchase). "
        "This data feeds the LSTM model and Knowledge Graph."
    ),
)
async def record_behavior(
    behavior: BehaviorInput,
    token_data: dict = Depends(verify_token),
):
    """
    Record a user behavior event.

    Collected data (Section 3.3.1):
        - user_id
        - product_id
        - action (view, click, add_to_cart)
        - timestamp

    Example (Section 3.3.2):
        POST /behavior
        {
            "user_id": 1,
            "product_id": 101,
            "action": "view",
            "timestamp": "2026-04-27T08:00:00Z"
        }

    This endpoint is called by:
        - product-service (when user views a product)
        - cart-service (when user adds to cart)
        - Frontend (when user clicks/searches)
    """
    event = BehaviorService.record(
        user_id=behavior.user_id,
        product_id=behavior.product_id,
        action=behavior.action.value,
        timestamp=behavior.timestamp,
        search_query=behavior.search_query,
        category_id=behavior.category_id,
    )

    return BehaviorResponse(
        status="recorded",
        message=f"Behavior '{behavior.action.value}' recorded for user {behavior.user_id}",
    )


@router.get(
    "/history/{user_id}",
    summary="Get User History",
    description="Get a user's behavior history for debugging and analytics.",
)
async def get_user_history(
    user_id: int,
    limit: int = 50,
    token_data: dict = Depends(verify_token),
):
    """Get behavior history for a specific user."""
    history = BehaviorService.get_user_history(user_id, limit)
    sequence = BehaviorService.get_user_sequence(user_id)

    return {
        "user_id": user_id,
        "history": history,
        "current_sequence": sequence,
        "total_events": len(history),
    }


@router.get(
    "/stats",
    summary="Behavior Statistics",
    description="Get aggregate statistics about collected behavior data.",
)
async def get_stats(
    token_data: dict = Depends(verify_token),
):
    """Get overall behavior tracking statistics."""
    return BehaviorService.get_stats()

@router.post(
    "/train",
    summary="Trigger LSTM Training",
    description="Train the LSTM model using the user behavior data collected so far (Section 3.4.3).",
)
async def train_model(
    epochs: int = 20,
    lr: float = 0.001,
    token_data: dict = Depends(verify_token),
):
    """
    Manually trigger LSTM training. 
    In production, this would be a background task or run offline.
    """
    from app.services.lstm_service import LSTMService
    
    sequences, targets = BehaviorService.get_training_data()
    
    if len(sequences) < 2:
        return {
            "status": "skipped",
            "message": "Không đủ dữ liệu Data Sequences (cần ít nhất 3 hành vi liên tiếp trở lên từ user). Hãy tạo thêm record_behavior."
        }
        
    LSTMService.train_on_sequences(sequences, targets, epochs=epochs, lr=lr)
    
    return {
        "status": "success",
        "message": f"LSTM Model đã train thành công với {len(sequences)} sequences chuỗi hành vi.",
        "epochs": epochs
    }
