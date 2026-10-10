# ============================================================================
# backend/routes/health.py
# ============================================================================

from fastapi import APIRouter

from backend.config import Config

router = APIRouter()


@router.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "RouteJudge API",
        "version": Config.API_VERSION,
        "endpoints": [
            {"path": "/classify", "method": "POST", "description": "Classify a query"},
            {"path": "/route", "method": "POST", "description": "Get model recommendation"},
            {"path": "/feedback", "method": "POST", "description": "Submit feedback"},
            {"path": "/stats", "method": "GET", "description": "Get statistics"},
            {"path": "/history", "method": "GET", "description": "Get paginated query history"},
            {"path": "/leaderboard", "method": "GET", "description": "Get model performance leaderboard"},
            {"path": "/health", "method": "GET", "description": "Health check"}
        ]
    }


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "model": Config.CLASSIFIER_MODEL}
