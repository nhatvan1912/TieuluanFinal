"""
Chatbot endpoint.
Implements Section 3.8.2: Chatbot tư vấn.

API: POST /chatbot
Input: "tôi cần laptop giá rẻ"
Output: "Bạn có thể tham khảo Laptop XYZ giá 10 triệu..."
"""

from fastapi import APIRouter, Depends
from app.models.schemas import ChatbotRequest, ChatbotResponse
from app.services.chatbot import ChatbotService
from app.api.dependencies import verify_token

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])


@router.post(
    "",
    response_model=ChatbotResponse,
    summary="AI Chatbot Consultation",
    description=(
        "AI-powered product consultation chatbot using RAG pipeline. "
        "Section 3.8.2: Chatbot tư vấn."
    ),
)
async def chatbot(
    request: ChatbotRequest,
    token_data: dict = Depends(verify_token),
):
    """
    Process a chatbot message and return a consultation response.

    Pipeline (Section 3.8.2):
        1. NLP hiểu intent — Detect what the user is looking for
        2. Retrieve sản phẩm — Search vector DB for matching products
        3. Generate response — Build natural language response

    Example:
        POST /chatbot
        {"message": "tôi cần laptop giá rẻ"}

        Response:
        {
            "response": "Bạn có thể tham khảo Laptop XYZ giá 10 triệu...",
            "retrieved_products": [...],
            "intent": "search_product"
        }

    Integration with ecom-final:
        - Embedded as a chat widget in the frontend
        - Can be called from any service that needs product consultation
        - Supports multi-turn conversations via conversation_id
    """
    return ChatbotService.process_message(request)
