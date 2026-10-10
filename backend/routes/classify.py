# ============================================================================
# backend/routes/classify.py
# ============================================================================

from fastapi import APIRouter, HTTPException

from backend.schemas import ClassifyRequest, ClassifyResponse
from backend.services.classifier_service import classify_query

router = APIRouter()


@router.post("/classify", response_model=ClassifyResponse)
async def classify(request: ClassifyRequest):
    """
    Classify a query as EASY, MEDIUM, or HARD.
    """
    try:
        difficulty, confidence, latency = classify_query(request.query)

        return ClassifyResponse(
            query=request.query,
            difficulty=difficulty,
            confidence=confidence,
            latency_ms=latency
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
