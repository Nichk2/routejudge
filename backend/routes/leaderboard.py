# ============================================================================
# backend/routes/leaderboard.py
# ============================================================================

import asyncio

from fastapi import APIRouter, HTTPException

from backend.schemas import LeaderboardResponse
from backend.services.leaderboard_service import get_leaderboard

router = APIRouter()

LEADERBOARD_TIMEOUT_SECONDS = 5.0


@router.get("/leaderboard", response_model=LeaderboardResponse)
async def get_leaderboard_endpoint():
    """
    Model performance leaderboard, computed from query_history ratings.
    Returns an empty list + explanatory message under MIN_QUERIES_FOR_LEADERBOARD.
    """
    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(get_leaderboard),
            timeout=LEADERBOARD_TIMEOUT_SECONDS
        )
        return LeaderboardResponse(**result)

    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Leaderboard query timed out")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
