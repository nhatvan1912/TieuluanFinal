"""
Configuration module for AI Service.
Loads settings from environment variables for flexible deployment
within the ecom-final microservice ecosystem.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    APP_NAME: str = "ai-service"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8008
    DEBUG: bool = True

    # Neo4j (Knowledge Graph - Section 3.5)
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "your_neo4j_password"

    # Inter-service communication (Chapter 4 - ecom-final integration)
    PRODUCT_SERVICE_URL: str = "http://product-service:8001"
    USER_SERVICE_URL: str = "http://user-service:8000"
    GATEWAY_URL: str = "http://gateway:80"

    # JWT (shared with gateway for auth validation)
    JWT_SECRET_KEY: str = "your-secret-key"
    JWT_ALGORITHM: str = "HS256"

    # LSTM Model (Section 3.4)
    LSTM_MODEL_PATH: str = "./app/data/lstm_model.pth"
    LSTM_INPUT_DIM: int = 10
    LSTM_HIDDEN_DIM: int = 64
    LSTM_OUTPUT_DIM: int = 500  # Increased to support larger product catalogs

    # Hybrid Model Weights (Section 3.7)
    # final_score = w1 * lstm + w2 * graph + w3 * rag
    WEIGHT_LSTM: float = 0.4
    WEIGHT_GRAPH: float = 0.3
    WEIGHT_RAG: float = 0.3

    # Embedding Model for RAG (Section 3.6)
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # LLM for RAG Generation (Section 3.6.1)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
