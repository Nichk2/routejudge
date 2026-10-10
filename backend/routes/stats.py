# ============================================================================
# backend/routes/stats.py
# ============================================================================

from fastapi import APIRouter, HTTPException

from backend.schemas import StatsResponse
from backend.services.stats_service import get_stats

router = APIRouter()


@router.get("/stats", response_model=StatsResponse)
async def get_stats_endpoint():
    """
    Get system statistics.
    """
    try:
        stats = get_stats()

        return StatsResponse(
            total_queries=stats["total_queries"],
            avg_latency_ms=stats["avg_latency_ms"],
            route_distribution=stats["route_distribution"],
            cost_saved=stats["cost_saved"],
            avg_user_rating=stats["avg_user_rating"]
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
