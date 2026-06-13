"""
Database and external service connections for AI Service.
Manages Neo4j driver lifecycle and provides connection utilities
for integration with other ecom-final services.
"""

from neo4j import GraphDatabase
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class Neo4jConnection:
    """Neo4j database connection manager for Knowledge Graph (Section 3.5)."""

    _driver = None

    @classmethod
    def get_driver(cls):
        if cls._driver is None:
            try:
                cls._driver = GraphDatabase.driver(
                    settings.NEO4J_URI,
                    auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
                )
                cls._driver.verify_connectivity()
                logger.info("Connected to Neo4j at %s", settings.NEO4J_URI)
            except Exception as e:
                logger.warning(
                    "Neo4j connection failed: %s. "
                    "Graph-based recommendations will use fallback.",
                    str(e),
                )
                cls._driver = None
        return cls._driver

    @classmethod
    def close(cls):
        if cls._driver is not None:
            cls._driver.close()
            cls._driver = None
            logger.info("Neo4j connection closed.")

    @classmethod
    def get_session(cls):
        driver = cls.get_driver()
        if driver is not None:
            return driver.session()
        return None
