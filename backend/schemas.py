# ============================================================================
# backend/schemas.py
# ============================================================================
"""
Pydantic models for request/response validation.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any

# Shared query length bounds — a query longer than this doesn't need
# classifying differently, and an unbounded body is a cheap DoS/cost vector
# against the classifier + RAG embedding pipeline.
QUERY_MIN_LENGTH = 1
QUERY_MAX_LENGTH = 2000


class ClassifyRequest(BaseModel):
    """Request model for /classify endpoint."""
    query: str = Field(..., min_length=QUERY_MIN_LENGTH, max_length=QUERY_MAX_LENGTH)

    @field_validator("query")
    @classmethod
    def query_must_not_be_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("query must not be blank")
        return stripped

    class Config:
        json_schema_extra = {
            "example": {
                "query": "What is the capital of France?"
            }
        }

class ClassifyResponse(BaseModel):
    """Response model for /classify endpoint."""
    query: str
    difficulty: str  # EASY, MEDIUM, HARD
    confidence: float
    latency_ms: float

class RouteRequest(BaseModel):
    """Request model for /route endpoint."""
    query: str = Field(..., min_length=QUERY_MIN_LENGTH, max_length=QUERY_MAX_LENGTH)

    @field_validator("query")
    @classmethod
    def query_must_not_be_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("query must not be blank")
        return stripped

    class Config:
        json_schema_extra = {
            "example": {
                "query": "Write a Python function to reverse a linked list"
            }
        }

class RouteResponse(BaseModel):
    """Response model for /route endpoint."""
    query_id: Optional[int] = None
    query: str
    difficulty: str
    recommended_model: str
    reasoning: str
    # Why the model was picked, as a code the frontend translates:
    # "classifier" (tier default), "history" (RAG override) or
    # "tier_floor" (RAG suggested a weaker model and was refused).
    reason_code: str
    rag_support: Optional[int] = None       # similar past queries RAG used
    rag_confidence: Optional[float] = None
    confidence: float
    rag_used: bool
    estimated_cost: float
    classifier_latency_ms: float            # measured on this request
    # Typical answer time of the recommended model (config.MODEL_LATENCY_MS);
    # None when it was never measured.
    estimated_latency_ms: Optional[float] = None
    alternatives: Optional[List[Dict[str, Any]]] = None

class FeedbackRequest(BaseModel):
    """Request model for /feedback endpoint."""
    query_id: int
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=1000)

class FeedbackResponse(BaseModel):
    """Response model for /feedback endpoint."""
    status: str
    message: str

class StatsResponse(BaseModel):
    """Response model for /stats endpoint."""
    total_queries: int
    avg_latency_ms: float
    route_distribution: Dict[str, int]
    cost_saved: float
    avg_user_rating: float

class HistoryItemResponse(BaseModel):
    """A single row from query_history, for /history."""
    id: int
    query: str
    difficulty: str
    model_used: Optional[str] = None
    user_rating: Optional[int] = None
    latency_ms: Optional[float] = None
    estimated_cost: Optional[float] = None
    timestamp: str

class HistoryResponse(BaseModel):
    """Response model for /history endpoint."""
    items: List[HistoryItemResponse]
    total: int

class LeaderboardEntry(BaseModel):
    """Per-model performance stats, for /leaderboard."""
    model: str
    precision: float   # 0-1: share of *rated* queries for this model scoring >=4
    f1_score: float    # 0-1: harmonic mean of precision and a rating-coverage proxy (see get_leaderboard) — not a classification F1
    total_queries: int
    avg_rating: float  # 0-5
    avg_cost: float    # USD
    rank: int          # 1-indexed, by precision descending

class LeaderboardResponse(BaseModel):
    """Response model for /leaderboard endpoint."""
    leaderboard: List[LeaderboardEntry]
    message: Optional[str] = None  # a reason code (e.g. "insufficient_data"), not display text — frontend translates it