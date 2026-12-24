# ============================================================================
# backend/routes/route.py
# ============================================================================

from fastapi import APIRouter, HTTPException, Request

from backend.config import MODEL_COSTS, MODEL_LATENCY_MS
from backend.core.limiter import limiter
from backend.schemas import RouteRequest, RouteResponse
from backend.repositories.query_history_repo import insert_query_log

router = APIRouter()

@router.post("/route", response_model=RouteResponse)
@limiter.limit("20/minute")
async def route_query(request: Request, body: RouteRequest):
    """
    Full routing with model recommendation — classifier decides the
    difficulty tier, RAG may override the tier's default model based on
    how similar past queries were rated (see backend/services/router_service.py).
    """
    try:
        # Step 1: Classify + (maybe) RAG-override the model. The Router
        # instance (and the SentenceTransformer it loads via RAGSystem) is
        # built once at startup — see main.py's startup_event — and lives
        # on app.state so every request reuses it.
        app_router = request.app.state.router
        result = app_router.route(body.query)
        difficulty = result["difficulty"]
        model = result["model"]
        cost = MODEL_COSTS.get(model, 0.0)

        # Step 2: Log the query
        query_id = insert_query_log(
            query=body.query,
            difficulty=difficulty,
            model=model,
            latency_ms=result["latency_ms"],
            cost=cost
        )

        # Step 3: Store the embedding for future RAG retrieval — best-effort,
        # must never break the response if it fails.
        if query_id is not None:
            try:
                app_router.rag.store_embedding(query_id, body.query)
            except Exception as e:
                print(f"⚠️ Failed to store embedding for query {query_id}: {e}")

        # Step 4: Prepare response
        # Built from config so it can't drift from the routing tables; latency
        # is None for models that were never measured.
        alternatives = [
            {"model": name, "cost": cost, "latency": MODEL_LATENCY_MS.get(name)}
            for name, cost in MODEL_COSTS.items()
        ]

        return RouteResponse(
            query_id=query_id,
            query=body.query,
            difficulty=difficulty,
            recommended_model=model,
            reasoning=result["reason"],
            reason_code=result["reason_code"],
            rag_support=result["rag_support"],
            rag_confidence=result["rag_confidence"],
            confidence=result["confidence"],
            rag_used=result["rag_used"],
            estimated_cost=cost,
            classifier_latency_ms=result["latency_ms"],
            estimated_latency_ms=MODEL_LATENCY_MS.get(model),
            alternatives=alternatives
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
