# ============================================================================
# backend/routes/feedback.py
# ============================================================================

from fastapi import APIRouter, HTTPException, Request

from backend.core.limiter import limiter
from backend.schemas import FeedbackRequest, FeedbackResponse
from backend.services.feedback_service import submit_feedback

router = APIRouter()


@router.post("/feedback", response_model=FeedbackResponse)
@limiter.limit("10/minute")
async def feedback(request: Request, body: FeedbackRequest):
    """
    Submit user feedback for a query.
    """
    try:
        found = submit_feedback(body.query_id, body.rating)
        if not found:
            raise HTTPException(status_code=404, detail="Query not found")

        return FeedbackResponse(
            status="success",
            message=f"Feedback recorded for query {body.query_id}"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
