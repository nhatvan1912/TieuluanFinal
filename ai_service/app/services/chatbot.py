"""
Chatbot Service - RAG-based product consultation chatbot.
Implements Section 3.8.2: Chatbot tư vấn.

Pipeline (Section 3.6.1):
    1. NLP hiểu intent
    2. Retrieve sản phẩm (Vector DB / FAISS)
    3. Generate response (Gemini LLM with product context)
"""

import logging
import re
import time
import uuid
from collections import OrderedDict
from typing import List, Optional
from app.config import settings
from app.models.schemas import (
    ChatbotRequest,
    ChatbotResponse,
    RetrievedProduct,
)
from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)

# ── Gemini LLM (lazy init) ──
_gemini_model = None


def _get_gemini_model():
    """Lazy-initialize the Gemini generative model."""
    global _gemini_model
    if _gemini_model is not None:
        return _gemini_model

    if not settings.GEMINI_API_KEY:
        logger.info("GEMINI_API_KEY not set — chatbot will use template-based responses.")
        return None

    try:
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        _gemini_model = genai.GenerativeModel(settings.GEMINI_MODEL)
        logger.info("Gemini model '%s' initialized for RAG Generation.", settings.GEMINI_MODEL)
        return _gemini_model
    except Exception as e:
        logger.warning("Failed to initialize Gemini: %s. Falling back to templates.", str(e))
        return None


# ── Intent Classification ──

class Intent:
    """User intent types for the chatbot."""
    SEARCH_PRODUCT = "search_product"
    ASK_PRICE = "ask_price"
    COMPARE = "compare"
    RECOMMEND = "recommend"
    GREETING = "greeting"
    UNKNOWN = "unknown"


# Simple keyword-based intent patterns
# In production, replace with a trained NLU model
INTENT_PATTERNS = {
    Intent.GREETING: [
        r"\b(xin chào|xin chao|hello|hi|chào|chao|hey)\b",
    ],
    Intent.SEARCH_PRODUCT: [
        r"\b(tìm|tim|cần|can|muốn mua|muon mua|tìm kiếm|tim kiem|cho tôi|cho toi|mua)\b",
        r"\b(laptop|điện thoại|dien thoai|phone|tablet|máy tính|may tinh|tai nghe)\b",
    ],
    Intent.ASK_PRICE: [
        r"\b(giá|gia|bao nhiêu|bao nhieu|rẻ|re|đắt|dat|chi phí|chi phi|tầm giá|tam gia)\b",
    ],
    Intent.COMPARE: [
        r"\b(so sánh|so sanh|khác nhau|khac nhau|tốt hơn|tot hon|nên chọn|nen chon)\b",
    ],
    Intent.RECOMMEND: [
        r"\b(gợi ý|goi y|đề xuất|de xuat|tư vấn|tu van|nên mua|nen mua|recommend)\b",
    ],
}


class ChatbotService:
    """
    RAG-based chatbot for product consultation.

    Pipeline (Section 3.8.2):
        Input: "tôi cần laptop giá rẻ"
        → NLP hiểu intent (search_product + ask_price)
        → Retrieve sản phẩm (FAISS vector search)
        → Generate response (Gemini LLM / template fallback)

    Output: "Bạn có thể tham khảo Laptop XYZ giá 10 triệu..."
    """

    # Conversation memory with LRU eviction and TTL
    _conversations: OrderedDict = OrderedDict()
    _MAX_CONVERSATIONS: int = 500
    _CONVERSATION_TTL: int = 7200  # 2 hours in seconds

    @classmethod
    def process_message(cls, request: ChatbotRequest) -> ChatbotResponse:
        """
        Process a chatbot message and generate a response.

        Implements the full RAG pipeline:
            1. Detect intent
            2. Retrieve relevant products
            3. Generate natural language response

        Args:
            request: ChatbotRequest with user's message

        Returns:
            ChatbotResponse with generated text and retrieved products
        """
        message = request.message.strip()
        conversation_id = request.conversation_id or str(uuid.uuid4())

        # Step 1: NLP - Understand intent (Section 3.8.2)
        intent = cls._detect_intent(message)
        logger.info(
            "Chatbot - Intent: %s, Message: '%s'",
            intent,
            message[:50],
        )

        # Step 2: Retrieve products (Section 3.6)
        retrieved_products = cls._retrieve_products(message, intent)

        # Step 3: Generate response (Section 3.6.1)
        # Try Gemini LLM first, fall back to templates
        response_text = cls._generate_response(
            message=message,
            intent=intent,
            products=retrieved_products,
            user_id=request.user_id,
            conversation_id=conversation_id,
        )

        # Evict stale conversations before storing new data
        cls._evict_stale_conversations()

        # Store conversation context with timestamp
        prev_messages = cls._conversations.get(conversation_id, {}).get("messages", [])
        cls._conversations[conversation_id] = {
            "messages": prev_messages + [
                {"role": "user", "content": message},
                {"role": "assistant", "content": response_text},
            ],
            "user_id": request.user_id,
            "last_active": time.time(),
        }
        # Move to end (most recently used)
        cls._conversations.move_to_end(conversation_id)

        return ChatbotResponse(
            response=response_text,
            retrieved_products=retrieved_products,
            intent=intent,
            conversation_id=conversation_id,
        )

    @classmethod
    def _evict_stale_conversations(cls):
        """Remove conversations older than TTL and enforce max size."""
        now = time.time()
        # Remove expired conversations
        expired = [
            cid for cid, data in cls._conversations.items()
            if now - data.get("last_active", 0) > cls._CONVERSATION_TTL
        ]
        for cid in expired:
            del cls._conversations[cid]
        if expired:
            logger.debug("Evicted %d expired conversations.", len(expired))

        # Enforce max size (LRU: oldest first)
        while len(cls._conversations) > cls._MAX_CONVERSATIONS:
            cls._conversations.popitem(last=False)

    @classmethod
    def _detect_intent(cls, message: str) -> str:
        """
        Detect user intent from message text.
        Uses keyword matching (can be upgraded to NLU model).
        """
        message_lower = message.lower()
        intent_scores = {}

        for intent, patterns in INTENT_PATTERNS.items():
            score = 0
            for pattern in patterns:
                if re.search(pattern, message_lower):
                    score += 1
            if score > 0:
                intent_scores[intent] = score

        if not intent_scores:
            return Intent.UNKNOWN

        return max(intent_scores, key=intent_scores.get)

    @classmethod
    def _retrieve_products(
        cls,
        message: str,
        intent: str,
        top_k: int = 5,
    ) -> List[RetrievedProduct]:
        """
        Retrieve relevant products using vector search.
        Implements Section 3.6: RAG retrieval step.
        """
        if intent in (Intent.GREETING,):
            return []

        results = VectorService.search(message, top_k=top_k)

        retrieved = []
        for product_id, score, data in results:
            retrieved.append(
                RetrievedProduct(
                    product_id=product_id,
                    name=data.get("name", f"Product {product_id}"),
                    price=data.get("price"),
                    description=data.get("description"),
                    similarity_score=round(score, 4),
                )
            )

        return retrieved

    @classmethod
    def _generate_response(
        cls,
        message: str,
        intent: str,
        products: List[RetrievedProduct],
        user_id: Optional[int] = None,
        conversation_id: Optional[str] = None,
    ) -> str:
        """
        Generate a natural language response.

        Implements Section 3.6.1 RAG Generation:
            1. Try Gemini LLM with retrieved product context
            2. Fall back to template-based if LLM unavailable
        """
        # Handle greeting without LLM
        if intent == Intent.GREETING:
            return (
                "Xin chào! 👋 Tôi là trợ lý mua sắm AI. "
                "Tôi có thể giúp bạn tìm kiếm sản phẩm, so sánh giá, "
                "hoặc tư vấn sản phẩm phù hợp. Bạn cần tìm gì?"
            )

        # Try LLM generation first
        llm_response = cls._generate_with_llm(
            message=message,
            intent=intent,
            products=products,
            conversation_id=conversation_id,
        )
        if llm_response:
            return llm_response

        # Fallback to template-based
        return cls._generate_with_template(message, intent, products)

    @classmethod
    def _generate_with_llm(
        cls,
        message: str,
        intent: str,
        products: List[RetrievedProduct],
        conversation_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Generate response using Gemini LLM (RAG Generation step).

        Builds a context-aware prompt from retrieved products and
        conversation history, then calls Gemini API.

        Returns None if LLM is unavailable, allowing fallback.
        """
        model = _get_gemini_model()
        if model is None:
            return None

        try:
            # Build product context for the LLM
            if products:
                product_lines = []
                for p in products:
                    price_str = f"{p.price:,.0f}đ" if p.price else "Liên hệ"
                    desc = p.description[:150] if p.description else "Không có mô tả"
                    product_lines.append(
                        f"- {p.name} (ID: {p.product_id}) — Giá: {price_str}\n  Mô tả: {desc}"
                    )
                product_context = "\n".join(product_lines)
            else:
                product_context = "(Không tìm thấy sản phẩm phù hợp)"

            # Build conversation history for multi-turn context
            history_text = ""
            if conversation_id and conversation_id in cls._conversations:
                prev_messages = cls._conversations[conversation_id].get("messages", [])
                if prev_messages:
                    recent = prev_messages[-6:]  # Last 3 turns
                    history_lines = [
                        f"{'Khách' if m['role'] == 'user' else 'Trợ lý'}: {m['content']}"
                        for m in recent
                    ]
                    history_text = (
                        "\n\n## Lịch sử hội thoại gần đây:\n" + "\n".join(history_lines)
                    )

            prompt = f"""Bạn là trợ lý mua sắm AI cho hệ thống thương mại điện tử.
Hãy tư vấn sản phẩm thân thiện, chuyên nghiệp, bằng tiếng Việt.

## Quy tắc:
- Trả lời ngắn gọn, có cấu trúc, dễ đọc
- Nếu có sản phẩm phù hợp, giới thiệu kèm giá và ưu điểm chính
- Nếu không tìm thấy sản phẩm, gợi ý khách mô tả rõ hơn
- Không bịa ra sản phẩm không có trong danh sách
- Sử dụng emoji phù hợp để tăng tính thân thiện

## Danh sách sản phẩm tìm được (từ cơ sở dữ liệu):
{product_context}

## Intent đã nhận diện: {intent}
{history_text}

## Câu hỏi của khách hàng:
"{message}"

Hãy trả lời:"""

            response = model.generate_content(prompt)
            generated_text = response.text.strip()

            if generated_text:
                logger.info("Gemini LLM generated response (%d chars)", len(generated_text))
                return generated_text

        except Exception as e:
            logger.warning("Gemini generation failed: %s. Falling back to template.", str(e))

        return None

    @classmethod
    def _generate_with_template(
        cls,
        message: str,
        intent: str,
        products: List[RetrievedProduct],
    ) -> str:
        """
        Template-based response fallback.
        Used when Gemini LLM is not available.
        """
        if intent == Intent.UNKNOWN and not products:
            return (
                "Tôi chưa hiểu rõ yêu cầu của bạn. "
                "Bạn có thể nói rõ hơn về sản phẩm bạn đang tìm kiếm không? "
                "Ví dụ: 'Tìm laptop giá rẻ' hoặc 'Tư vấn điện thoại tầm 10 triệu'."
            )

        if not products:
            return (
                f"Tôi đã tìm kiếm theo yêu cầu '{message}' "
                "nhưng chưa tìm thấy sản phẩm phù hợp. "
                "Bạn có thể thử mô tả chi tiết hơn không?"
            )

        # Build response with retrieved products
        response_parts = []

        if intent == Intent.ASK_PRICE:
            response_parts.append(
                f"Dựa trên yêu cầu về giá của bạn, "
                f"tôi tìm thấy {len(products)} sản phẩm phù hợp:"
            )
        elif intent == Intent.COMPARE:
            response_parts.append(
                "Dưới đây là các sản phẩm để bạn so sánh:"
            )
        elif intent == Intent.RECOMMEND:
            response_parts.append(
                f"Tôi gợi ý cho bạn {len(products)} sản phẩm sau:"
            )
        else:
            response_parts.append(
                f"Tôi tìm thấy {len(products)} sản phẩm phù hợp với yêu cầu của bạn:"
            )

        for i, product in enumerate(products, 1):
            price_str = (
                f"{product.price:,.0f}đ" if product.price else "Liên hệ"
            )
            response_parts.append(
                f"\n{i}. **{product.name}** - {price_str}"
            )
            if product.description:
                response_parts.append(f"   {product.description[:100]}...")

        response_parts.append(
            "\n\nBạn muốn tìm hiểu thêm về sản phẩm nào không?"
        )

        return "\n".join(response_parts)
