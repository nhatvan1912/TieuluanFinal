"""
User Behavior Service - Tracks and processes user behavior data.
Implements Section 3.3: Data Collection.

Collects: user_id, product_id, action (view, click, add_to_cart), timestamp
Used to build sequences for LSTM and graph edges for Neo4j.

Persistence: Saves/loads behavior data to/from disk so that data
survives container restarts.
"""

import json
import logging
import os
from datetime import datetime
from typing import List, Dict, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)

# Persistence path
_BEHAVIOR_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "data",
    "behavior_store.json",
)


class BehaviorService:
    """
    Service for tracking and processing user behavior.
    Stores behavior data in-memory with periodic file-based persistence.

    In production, this would be backed by a message queue (Redis/RabbitMQ)
    and a persistent store (MongoDB/PostgreSQL).
    """

    # In-memory behavior store (per user)
    # Structure: {user_id: [(product_id, action, timestamp), ...]}
    _behaviors: Dict[int, List[dict]] = defaultdict(list)

    # User interaction sequences for LSTM (Section 3.3.2)
    # Structure: {user_id: [product_id_1, product_id_2, ...]}
    _sequences: Dict[int, List[int]] = defaultdict(list)

    # Track whether we have unsaved changes
    _dirty: bool = False

    @classmethod
    def record(
        cls,
        user_id: int,
        product_id: int,
        action: str,
        timestamp: Optional[datetime] = None,
        search_query: Optional[str] = None,
        category_id: Optional[int] = None,
    ) -> dict:
        """
        Record a user behavior event.

        Maps to Section 3.3.1:
            user_id, product_id, action (view, click, add_to_cart), timestamp

        Args:
            user_id: ID of the user
            product_id: ID of the product
            action: Type of action (view, click, search, add_to_cart, purchase)
            timestamp: When the event occurred
            search_query: Search query if applicable
            category_id: Category context

        Returns:
            Recorded event data
        """
        if timestamp is None:
            timestamp = datetime.utcnow()

        event = {
            "user_id": user_id,
            "product_id": product_id,
            "action": action,
            "timestamp": timestamp.isoformat(),
            "search_query": search_query,
            "category_id": category_id,
        }

        # Store behavior
        cls._behaviors[user_id].append(event)

        # Update user sequence for LSTM
        cls._sequences[user_id].append(product_id)

        # Keep sequences manageable (last 100 interactions)
        if len(cls._sequences[user_id]) > 100:
            cls._sequences[user_id] = cls._sequences[user_id][-100:]

        # Keep behavior history manageable (last 500 events per user)
        if len(cls._behaviors[user_id]) > 500:
            cls._behaviors[user_id] = cls._behaviors[user_id][-500:]

        cls._dirty = True

        logger.info(
            "Recorded behavior: user=%d, product=%d, action=%s",
            user_id,
            product_id,
            action,
        )

        # Forward to graph service asynchronously
        try:
            from app.services.graph_service import GraphService
            GraphService.record_interaction(user_id, product_id, action)
        except Exception as e:
            logger.debug("Graph update skipped: %s", str(e))

        # Auto-save every 50 new events
        total_events = sum(len(events) for events in cls._behaviors.values())
        if cls._dirty and total_events % 50 == 0:
            cls.save_to_disk()

        return event

    @classmethod
    def get_user_sequence(
        cls,
        user_id: int,
        max_length: int = 10,
    ) -> List[int]:
        """
        Get a user's product interaction sequence for LSTM input.

        Args:
            user_id: User ID
            max_length: Maximum sequence length

        Returns:
            List of product IDs in interaction order
        """
        sequence = cls._sequences.get(user_id, [])
        return sequence[-max_length:] if sequence else []

    @classmethod
    def get_user_history(
        cls,
        user_id: int,
        limit: int = 50,
    ) -> List[dict]:
        """
        Get a user's full behavior history.

        Args:
            user_id: User ID
            limit: Maximum number of events to return

        Returns:
            List of behavior events (most recent first)
        """
        history = cls._behaviors.get(user_id, [])
        return list(reversed(history[-limit:]))

    @classmethod
    def get_user_purchased_products(cls, user_id: int) -> List[int]:
        """Get list of product IDs the user has purchased."""
        return [
            event["product_id"]
            for event in cls._behaviors.get(user_id, [])
            if event["action"] in ("purchase", "add_to_cart")
        ]

    @classmethod
    def get_training_data(cls) -> tuple:
        """
        Prepare training data for LSTM from collected behaviors.
        Creates input sequences and target products.

        Returns:
            (sequences, targets) for LSTM training
        """
        all_sequences = []
        all_targets = []

        for user_id, sequence in cls._sequences.items():
            if len(sequence) < 3:
                continue

            # Create sliding windows
            for i in range(2, len(sequence)):
                input_seq = sequence[max(0, i - 10):i]
                target = sequence[i]
                all_sequences.append(input_seq)
                all_targets.append(target)

        return all_sequences, all_targets

    @classmethod
    def get_stats(cls) -> dict:
        """Get statistics about collected behavior data."""
        total_events = sum(len(events) for events in cls._behaviors.values())
        return {
            "total_users": len(cls._behaviors),
            "total_events": total_events,
            "total_sequences": len(cls._sequences),
        }

    # ── Persistence ──

    @classmethod
    def save_to_disk(cls):
        """Persist behavior data to disk for crash recovery."""
        if not cls._dirty:
            return

        try:
            os.makedirs(os.path.dirname(_BEHAVIOR_PATH), exist_ok=True)
            data = {
                "behaviors": {
                    str(uid): events
                    for uid, events in cls._behaviors.items()
                },
                "sequences": {
                    str(uid): seq
                    for uid, seq in cls._sequences.items()
                },
            }
            with open(_BEHAVIOR_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)

            cls._dirty = False
            total = sum(len(e) for e in cls._behaviors.values())
            logger.info(
                "BehaviorService: saved %d events for %d users to disk.",
                total,
                len(cls._behaviors),
            )
        except Exception as e:
            logger.warning("Failed to save behavior data: %s", str(e))

    @classmethod
    def load_from_disk(cls):
        """Load behavior data from disk on startup."""
        if not os.path.exists(_BEHAVIOR_PATH):
            logger.info("No behavior data file found, starting fresh.")
            return

        try:
            with open(_BEHAVIOR_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)

            cls._behaviors = defaultdict(list)
            for uid_str, events in data.get("behaviors", {}).items():
                cls._behaviors[int(uid_str)] = events

            cls._sequences = defaultdict(list)
            for uid_str, seq in data.get("sequences", {}).items():
                cls._sequences[int(uid_str)] = seq

            cls._dirty = False
            total = sum(len(e) for e in cls._behaviors.values())
            logger.info(
                "BehaviorService: loaded %d events for %d users from disk.",
                total,
                len(cls._behaviors),
            )
        except Exception as e:
            logger.warning("Failed to load behavior data: %s", str(e))
