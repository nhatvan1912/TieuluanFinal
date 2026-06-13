"""
Recommendation Service - Hybrid model combining LSTM + Graph + RAG.
Implements Section 3.7: Kết hợp Hybrid Model.

Final recommendation formula:
    final_score = w1 * lstm + w2 * graph + w3 * rag
"""

import logging
from typing import List, Optional
from app.config import settings
from app.models.schemas import ProductScore, RecommendationResponse
from app.services.lstm_service import LSTMService
from app.services.graph_service import GraphService
from app.services.vector_service import VectorService
from app.services.behavior import BehaviorService

logger = logging.getLogger(__name__)


class RecommendationService:
    """
    Hybrid recommendation engine combining three models:
        1. LSTM (Section 3.4): Sequence-based prediction
        2. Graph (Section 3.5): Relationship-based recommendation
        3. RAG (Section 3.6): Semantic similarity search

    Weights are configurable via environment variables (Section 3.7):
        WEIGHT_LSTM, WEIGHT_GRAPH, WEIGHT_RAG
    """

    @classmethod
    def get_recommendations(
        cls,
        user_id: int,
        limit: int = 10,
        category_id: Optional[int] = None,
    ) -> RecommendationResponse:
        """
        Generate hybrid recommendations for a user.

        Implements Section 3.8.1:
            GET /recommend?user_id=1
            Output: [101, 102, 205]

        Args:
            user_id: User to recommend for
            limit: Number of recommendations
            category_id: Optional category filter

        Returns:
            RecommendationResponse with scored product list
        """
        all_scores = {}  # {product_id: {"lstm": score, "graph": score, "rag": score}}
        model_used = "hybrid"

        # ── 1. LSTM Predictions (Section 3.4) ──
        lstm_scores = cls._get_lstm_scores(user_id, limit)
        for pid, score in lstm_scores:
            if pid not in all_scores:
                all_scores[pid] = {"lstm": 0, "graph": 0, "rag": 0}
            all_scores[pid]["lstm"] = score

        # ── 2. Graph Recommendations (Section 3.5) ──
        graph_scores = cls._get_graph_scores(user_id, limit)
        for pid, score in graph_scores:
            if pid not in all_scores:
                all_scores[pid] = {"lstm": 0, "graph": 0, "rag": 0}
            all_scores[pid]["graph"] = score

        # ── 3. RAG/Vector Search (Section 3.6) ──
        rag_scores = cls._get_rag_scores(user_id, limit)
        for pid, score in rag_scores:
            if pid not in all_scores:
                all_scores[pid] = {"lstm": 0, "graph": 0, "rag": 0}
            all_scores[pid]["rag"] = score

        # ── Combine: Hybrid Model (Section 3.7) ──
        # final_score = w1 * lstm + w2 * graph + w3 * rag
        w1 = settings.WEIGHT_LSTM
        w2 = settings.WEIGHT_GRAPH
        w3 = settings.WEIGHT_RAG

        final_scores = []
        for pid, scores in all_scores.items():
            combined = (
                w1 * scores["lstm"]
                + w2 * scores["graph"]
                + w3 * scores["rag"]
            )

            # Determine dominant model
            source = max(scores, key=scores.get)

            final_scores.append(
                ProductScore(
                    product_id=pid,
                    score=min(combined, 1.0),
                    source=source,
                )
            )

        # Sort by score descending
        final_scores.sort(key=lambda x: x.score, reverse=True)

        # If no scores from any model, use fallback
        if not final_scores:
            final_scores = cls._get_popular_products(limit)
            model_used = "popular_fallback"

        return RecommendationResponse(
            user_id=user_id,
            recommendations=final_scores[:limit],
            model_used=model_used,
        )

    @classmethod
    def _get_lstm_scores(
        cls,
        user_id: int,
        limit: int,
    ) -> List[tuple]:
        """Get LSTM-based predictions from user's behavior sequence."""
        if not LSTMService.is_ready():
            return []

        # Get user's interaction sequence
        sequence = BehaviorService.get_user_sequence(user_id)
        if not sequence:
            return []

        # Get excluded products (already purchased)
        exclude = BehaviorService.get_user_purchased_products(user_id)

        predictions = LSTMService.predict(
            user_sequence=sequence,
            top_k=max(limit * 3, 30),
            exclude_ids=exclude,
        )
        
        # Filter to only valid products in our database
        valid_preds = []
        for pid, score in predictions:
            if pid in VectorService._product_data:
                valid_preds.append((pid, score))
            if len(valid_preds) >= limit:
                break
                
        return valid_preds

    @classmethod
    def _get_graph_scores(
        cls,
        user_id: int,
        limit: int,
    ) -> List[tuple]:
        """Get graph-based recommendations from Neo4j."""
        if not GraphService.is_ready():
            return []

        return GraphService.get_recommendations(user_id, limit)

    @classmethod
    def _get_rag_scores(
        cls,
        user_id: int,
        limit: int,
    ) -> List[tuple]:
        """
        Get RAG-based scores by searching for products
        similar to the user's recent interactions.
        """
        if not VectorService.is_ready():
            return []

        # Build a query from user's recent behavior
        history = BehaviorService.get_user_history(user_id, limit=5)
        if not history:
            return []

        # Use search queries or product context
        search_terms = []
        for event in history:
            if event.get("search_query"):
                search_terms.append(event["search_query"])
            elif event.get("product_id"):
                product_data = VectorService._product_data.get(event["product_id"], {})
                if product_data.get("name"):
                    search_terms.append(product_data["name"])

        if not search_terms:
            # Fallback: use category or generic terms
            return []

        query = " ".join(search_terms[:3])
        results = VectorService.search(query, top_k=limit)

        # Normalize scores
        if not results:
            return []

        max_score = max(r[1] for r in results) if results else 1.0
        return [(pid, score / max_score) for pid, score, _ in results]

    @classmethod
    def _get_popular_products(cls, limit: int) -> List[ProductScore]:
        """Fallback: return popular/trending products."""
        # In production, this would query product-service or analytics
        # For now, return sample products
        popular = VectorService._product_data
        results = []
        for pid, data in list(popular.items())[:limit]:
            results.append(
                ProductScore(
                    product_id=pid,
                    score=0.5,
                    source="popular",
                )
            )
        return results
