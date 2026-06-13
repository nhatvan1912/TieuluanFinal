"""
Graph Service - Neo4j Knowledge Graph operations.
Implements Section 3.5: Knowledge Graph for product recommendations.

Manages graph relationships:
    - User -[BUY]-> Product
    - User -[VIEW]-> Product
    - Product -[SIMILAR]-> Product

Fix applied: Uses execute_write / execute_read transaction functions
instead of raw session.run(). This enables the Neo4j driver's built-in
retry logic for transient errors (network hiccups, lock contention).
"""

import logging
from typing import List, Tuple, Optional
from app.core.database import Neo4jConnection
from app.models.graph_model import GraphQueries

logger = logging.getLogger(__name__)


class GraphService:
    """
    Service layer for Neo4j Knowledge Graph operations.
    Provides graph-based product recommendations.
    """

    @classmethod
    def record_interaction(
        cls,
        user_id: int,
        product_id: int,
        action: str,
    ) -> bool:
        """
        Record a user-product interaction in the graph.

        Creates/updates edges based on action type:
            - view → VIEW edge
            - click → VIEW edge
            - add_to_cart → ADD_TO_CART edge
            - purchase → BUY edge

        Args:
            user_id: The user's ID
            product_id: The product's ID
            action: Type of interaction

        Returns:
            True if recorded successfully
        """
        session = Neo4jConnection.get_session()
        if session is None:
            logger.debug("Neo4j not available, skipping graph update.")
            return False

        try:
            action_to_query = {
                "view": GraphQueries.CREATE_VIEW_RELATION,
                "click": GraphQueries.CREATE_VIEW_RELATION,
                "add_to_cart": GraphQueries.CREATE_CART_RELATION,
                "purchase": GraphQueries.CREATE_BUY_RELATION,
            }
            query = action_to_query.get(action, GraphQueries.CREATE_VIEW_RELATION)

            def _write_tx(tx):
                tx.run(GraphQueries.CREATE_USER, user_id=user_id)
                tx.run(query, user_id=user_id, product_id=product_id)

            with session:
                session.execute_write(_write_tx)
            return True
        except Exception as e:
            logger.error("Error recording graph interaction: %s", str(e))
            return False

    @classmethod
    def get_recommendations(
        cls,
        user_id: int,
        limit: int = 10,
    ) -> List[Tuple[int, float]]:
        """
        Get graph-based product recommendations.
        Implements Section 3.5.3 recommendation queries.

        Combines results from:
            1. Purchase similarity (SIMILAR edges)
            2. Collaborative filtering (users who bought also bought)
            3. Content-based (same category)

        Args:
            user_id: User to get recommendations for
            limit: Maximum number of recommendations

        Returns:
            List of (product_id, normalized_score) tuples
        """
        session = Neo4jConnection.get_session()
        if session is None:
            logger.debug("Neo4j not available, returning empty graph recommendations.")
            return []

        all_scores = {}

        try:
            def _read_tx(tx):
                scores = {}

                # 1. Purchase-based similarity
                result = tx.run(
                    GraphQueries.RECOMMEND_BY_PURCHASE,
                    user_id=user_id,
                    limit=limit,
                )
                for record in result:
                    pid = record["product_id"]
                    score = record["score"]
                    scores[pid] = scores.get(pid, 0) + score * 1.5

                # 2. Collaborative filtering
                result = tx.run(
                    GraphQueries.RECOMMEND_COLLABORATIVE,
                    user_id=user_id,
                    limit=limit,
                )
                for record in result:
                    pid = record["product_id"]
                    score = record["score"]
                    scores[pid] = scores.get(pid, 0) + score * 1.0

                # 3. Category-based
                result = tx.run(
                    GraphQueries.RECOMMEND_BY_CATEGORY,
                    user_id=user_id,
                    limit=limit,
                )
                for record in result:
                    pid = record["product_id"]
                    score = record["score"]
                    scores[pid] = scores.get(pid, 0) + score * 0.8

                return scores

            with session:
                all_scores = session.execute_read(_read_tx)

        except Exception as e:
            logger.error("Error getting graph recommendations: %s", str(e))
            return []

        if not all_scores:
            return []

        # Normalize scores to [0, 1]
        max_score = max(all_scores.values())
        normalized = [
            (pid, score / max_score)
            for pid, score in sorted(
                all_scores.items(),
                key=lambda x: x[1],
                reverse=True,
            )
        ]
        return normalized[:limit]

    @classmethod
    def sync_product(
        cls,
        product_id: int,
        name: str,
        price: float,
        category_id: int = None,
        description: str = None,
    ) -> bool:
        """
        Sync a product from product-service into the graph.

        Args:
            product_id: Product ID from product-service
            name: Product name
            price: Product price
            category_id: Category ID
            description: Product description

        Returns:
            True if synced successfully
        """
        session = Neo4jConnection.get_session()
        if session is None:
            return False

        try:
            def _write_tx(tx):
                tx.run(
                    GraphQueries.CREATE_PRODUCT,
                    product_id=product_id,
                    name=name,
                    price=price,
                    category_id=category_id,
                    description=description or "",
                )

            with session:
                session.execute_write(_write_tx)
            return True
        except Exception as e:
            logger.error("Error syncing product to graph: %s", str(e))
            return False

    @classmethod
    def create_similarity(
        cls,
        product_id_1: int,
        product_id_2: int,
        score: float = 1.0,
    ) -> bool:
        """Create a SIMILAR edge between two products."""
        session = Neo4jConnection.get_session()
        if session is None:
            return False

        try:
            def _write_tx(tx):
                tx.run(
                    GraphQueries.CREATE_SIMILAR_RELATION,
                    product_id_1=product_id_1,
                    product_id_2=product_id_2,
                    score=score,
                )

            with session:
                session.execute_write(_write_tx)
            return True
        except Exception as e:
            logger.error("Error creating similarity: %s", str(e))
            return False

    @classmethod
    def is_ready(cls) -> bool:
        """Check if Neo4j is connected and ready."""
        return Neo4jConnection.get_driver() is not None
