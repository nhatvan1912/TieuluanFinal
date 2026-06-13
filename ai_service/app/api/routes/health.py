"""
Health check endpoint for gateway integration.
Used by Nginx/API Gateway to verify AI service availability.
"""

from fastapi import APIRouter
from app.models.schemas import HealthResponse
from app.services.lstm_service import LSTMService
from app.services.graph_service import GraphService
from app.services.vector_service import VectorService
from app.services.behavior import BehaviorService

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description="Check the health status of AI Service and its components.",
)
async def health_check():
    """
    Health check endpoint.
    Returns component status for monitoring (Section 4.9).

    Used by:
        - Nginx gateway health checks
        - Docker health checks
        - Kubernetes liveness/readiness probes
    """
    components = {
        "lstm_model": "ready" if LSTMService.is_ready() else "not_ready",
        "knowledge_graph": "ready" if GraphService.is_ready() else "not_connected",
        "vector_db": "ready" if VectorService.is_ready() else "not_ready",
        "behavior_tracker": BehaviorService.get_stats(),
    }

    overall_status = "healthy"
    # Service is degraded if core components are down
    if not LSTMService.is_ready() and not VectorService.is_ready():
        overall_status = "degraded"

    return HealthResponse(
        service="ai-service",
        status=overall_status,
        components=components,
    )
