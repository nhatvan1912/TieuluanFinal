"""
AI Service - Main FastAPI Application.
Entry point for the AI microservice in the ecom-final system.

This service provides:
    1. Product Recommendations (Section 3.8.1)
    2. AI Chatbot Consultation (Section 3.8.2)

Tech Stack (Section 3.9.1):
    - FastAPI (service framework)
    - PyTorch (LSTM model)
    - Neo4j (Knowledge Graph)
    - FAISS (Vector DB)
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.core.events import startup_handler, shutdown_handler
from app.api.routes import health, recommend, chatbot, behavior, products

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Application Lifecycle ──

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle: startup and shutdown."""
    await startup_handler()
    yield
    await shutdown_handler()


# ── FastAPI Application ──

app = FastAPI(
    title="AI Service - Ecom Final",
    description=(
        "AI-powered product recommendation and consultation service "
        "for the ecom-final microservice platform.\n\n"
        "## Features\n"
        "- **Recommendation Engine**: Hybrid model (LSTM + Graph + RAG)\n"
        "- **Chatbot**: Natural language product consultation\n"
        "- **Behavior Tracking**: User interaction data collection\n\n"
        "## Architecture\n"
        "This service is designed as an independent microservice that "
        "communicates with other ecom services via REST API.\n\n"
        "See: Chapter 3 & 4 of the architecture document."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


# ── CORS Middleware ──
# Allow cross-origin requests for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to gateway URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Register Routes ──
app.include_router(health.router, prefix="/api")
app.include_router(recommend.router, prefix="/api")
app.include_router(chatbot.router, prefix="/api")
app.include_router(behavior.router, prefix="/api")
app.include_router(products.router, prefix="/api")


# ── Root Endpoint ──

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - service information."""
    return {
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "description": "AI Service for ecom-final microservice platform",
        "docs": "/docs",
        "endpoints": {
            "health": "/api/health",
            "recommend": "/api/recommend?user_id=1",
            "chatbot": "/api/chatbot",
            "behavior": "/api/behavior",
        },
    }
