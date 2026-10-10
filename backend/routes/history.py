# ============================================================================
# backend/routes/history.py
# ============================================================================

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from backend.schemas import HistoryResponse
from backend.services.history_service import get_history

router = APIRouter()


@router.get("/history", response_model=HistoryResponse)
async def get_history_endpoint(
    page: int = Query(1, ge=1),
    pageSize: int = Query(10, ge=1, le=100),
    search: Optional[str] = None,
    difficulty: Optional[str] = None,
    sortBy: str = "timestamp",
    sortOrder: str = "desc"
):
    """
    Paginated, filtered, sorted query history.
    """
    try:
        result = get_history(
            page=page,
            page_size=pageSize,
            search=search,
            difficulty=difficulty,
            sort_by=sortBy,
            sort_order=sortOrder
        )
        return HistoryResponse(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
