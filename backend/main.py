# ============================================================================
# backend/main.py
# ============================================================================
"""
RouteJudge FastAPI Backend.

Endpoints:
- POST /classify: Classify a query
- POST /route: Full routing with recommendation
- POST /feedback: Submit user feedback
- GET /stats: Get system statistics
- GET /health: Health check

App wiring only — routing logic lives in routes/, business logic in
services/, data access in repositories/. See backend/CLAUDE.md.
"""

import pyfiglet
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from backend.config import Config
from backend.core.limiter import limiter
from backend.repositories.query_history_repo import init_db
from backend.services.router_service import Router
from backend.routes import classify, route, feedback, stats, history, leaderboard, health

# Startup banner — printed once at import time, before Uvicorn's own log
# lines start, so it's the first thing visible whether run locally or via
# `docker compose up`.
_CYAN = "\033[1;36m"
_RESET = "\033[0m"
print(_CYAN + pyfiglet.figlet_format("RouteJudge", font="slant") + _RESET)
print(_CYAN + "  Intelligent LLM Routing" + _RESET + "\n")

# Initialize FastAPI app
app = FastAPI(
    title=Config.API_TITLE,
    version=Config.API_VERSION,
    description=Config.API_DESCRIPTION
)

# Rate limiting — protects /route (classifier + RAG embedding cost per call)
# and /feedback (unauthenticated rating writes that feed RAG scoring) from
# abuse. Per-route limits are set on the individual endpoints; the shared
# Limiter instance lives in backend/core/limiter.py to avoid a circular
# import with the route modules below.
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[Config.FRONTEND_URL, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(classify.router)
app.include_router(route.router)
app.include_router(feedback.router)
app.include_router(stats.router)
app.include_router(history.router)
app.include_router(leaderboard.router)

# ============================================================================
# Startup
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize database and the router (incl. RAG's embedding model) on startup."""
    init_db()
    print("✅ Database initialized")
    # Built here, not at import time — Router() loads a SentenceTransformer
    # embedding model, which is too expensive to redo per-request or per-import.
    # Lives on app.state so every route module can reach the same instance.
    app.state.router = Router()
    print("✅ Router initialized (classifier + RAG)")
    print(f"🚀 RouteJudge API running on http://localhost:8000")
