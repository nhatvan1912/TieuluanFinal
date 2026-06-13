"""
Startup and shutdown event handlers for AI Service.
Initializes ML models, vector DB, and graph connections on startup;
cleans up resources and persists data on shutdown.
"""

import logging
from app.config import settings
from app.core.database import Neo4jConnection
from app.services.lstm_service import LSTMService
from app.services.vector_service import VectorService
from app.services.vocab_mapper import VocabMapper
from app.services.behavior import BehaviorService

logger = logging.getLogger(__name__)


async def startup_handler():
    """Initialize all AI components on application startup."""
    logger.info("=== AI Service Starting ===")

    # 1. Load persisted behavior data (Section 3.3)
    try:
        BehaviorService.load_from_disk()
        logger.info("Behavior data loaded from disk.")
    except Exception as e:
        logger.warning("Behavior data load failed: %s", str(e))

    # 2. Load VocabMapper (LSTM ID mapping)
    try:
        VocabMapper.load()
        logger.info("VocabMapper loaded.")
    except Exception as e:
        logger.warning("VocabMapper load failed: %s", str(e))

    # 3. Initialize Vector DB / FAISS (Section 3.6)
    #    This must run before LSTM so we know how many products exist.
    try:
        VectorService.initialize()
        logger.info("Vector DB (FAISS) initialized.")
    except Exception as e:
        logger.warning("Vector DB initialization failed: %s", str(e))

    # 4. Register product IDs in VocabMapper
    product_ids = list(VectorService._product_data.keys())
    if product_ids:
        VocabMapper.build_from_product_ids(product_ids)
        logger.info(
            "VocabMapper updated with %d product IDs (vocab_size=%d).",
            len(product_ids),
            VocabMapper.vocab_size(),
        )

    # 5. Initialize LSTM model (Section 3.4)
    #    Uses VocabMapper.vocab_size() for output_dim
    try:
        LSTMService.initialize()
        logger.info("LSTM model initialized.")
    except Exception as e:
        logger.warning("LSTM initialization failed: %s", str(e))

    # 6. Initialize Neo4j connection (Section 3.5) and sync products
    try:
        driver = Neo4jConnection.get_driver()
        if driver is not None:
            logger.info("Neo4j connected. Auto-syncing local product catalog into graph database...")
            from app.services.graph_service import GraphService
            synced_count = 0
            for pid, data in VectorService._product_data.items():
                success = GraphService.sync_product(
                    product_id=pid,
                    name=data.get("name", ""),
                    price=data.get("price", 0),
                    category_id=data.get("category_id"),
                    description=data.get("description", ""),
                )
                if success:
                    synced_count += 1
            logger.info("Successfully auto-synced %d products to Neo4j graph database on startup.", synced_count)
    except Exception as e:
        logger.warning("Neo4j initialization or automatic product sync failed: %s", str(e))

    # 7. Pre-warm Gemini LLM connection
    try:
        from app.services.chatbot import _get_gemini_model
        _get_gemini_model()
    except Exception as e:
        logger.info("Gemini LLM pre-warm skipped: %s", str(e))

    logger.info("=== AI Service Ready ===")


async def shutdown_handler():
    """Clean up resources and persist data on application shutdown."""
    logger.info("=== AI Service Shutting Down ===")

    # Persist all in-memory data before exit
    try:
        BehaviorService.save_to_disk()
        logger.info("Behavior data saved to disk.")
    except Exception as e:
        logger.warning("Behavior data save failed: %s", str(e))

    try:
        VocabMapper.save()
        logger.info("VocabMapper saved to disk.")
    except Exception as e:
        logger.warning("VocabMapper save failed: %s", str(e))

    try:
        VectorService.save_to_disk()
        logger.info("Vector data saved to disk.")
    except Exception as e:
        logger.warning("Vector data save failed: %s", str(e))

    Neo4jConnection.close()
    logger.info("=== AI Service Stopped ===")
