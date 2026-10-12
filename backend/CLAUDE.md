# RouteJudge Backend — Context & Conventions

This project is being built **in stages**. Pieces that look unfinished or unwired are usually mid-build, not mistakes — check with the user before "fixing" them by deleting or bypassing.

## Stack

FastAPI · Pydantic (request/response models) · SQLite via the raw `sqlite3` stdlib module (no ORM) · Ollama (local models: TinyLlama classifier, Qwen) · OpenAI GPT-4 (cost-estimated, for HARD-tier routing) · Modal (GPU training infra — separate concern from serving, see `training/`).

## Architecture: routes → services → repositories

`main.py` is app wiring only (FastAPI instance, CORS, router registration, startup event) — no endpoint logic and no `sqlite3` calls live there anymore.

- `routes/` — one `APIRouter` per resource (`classify.py`, `route.py`, `feedback.py`, `stats.py`, `history.py`, `leaderboard.py`, `health.py`). Handlers validate the request, call a service, wrap the result in a response model, and `try/except` into `HTTPException`. No SQL, no business logic here.
- `services/` — business logic. `router_service.py` (the `Router` class, tier defaults + RAG override policy), `classifier_service.py`, `stats_service.py` (derives `cost_saved` from raw repo aggregates), `leaderboard_service.py` (turns raw per-model rows into the precision/f1 proxy scores), `history_service.py`, `feedback_service.py`.
- `repositories/query_history_repo.py` — the **only** place with `sqlite3.connect(...)` for the `query_history` table (via `repositories/connection.py`'s `get_connection()`). Returns plain dicts/rows, no response models.
- `core/rag.py` — `RAGSystem`, external/integration concern (SentenceTransformer embeddings + its own `query_embeddings`/`query_history` table access), kept separate from the routing business logic in `services/router_service.py`.
- `schemas.py` — Pydantic request/response models (was `models.py`).

If asked to add a new query, follow this split: SQL goes in `repositories/`, the decision/aggregation logic goes in `services/`, the endpoint in `routes/` stays thin.

## RAG — wired in, with a tiered override policy

`services/router_service.py` (`Router.route()`) is what `/route` actually calls now. It always starts from the classifier's tier-default model (`EASY`→tinyllama, `MEDIUM`→qwen2.5:3b, `HARD`→gpt-4), then asks `rag.py`'s `RAGSystem.get_best_model_for_query()` — embed the query, find the 5 most similar past queries (cosine similarity ≥ 0.5), and score models by how their similar-query ratings + costs came out — for a recommendation. **The RAG recommendation only wins if the tier's bar is cleared**, defined at the top of `router.py`:

| Tier | Override condition |
|---|---|
| EASY | confidence > 0.8 **and** ≥ 3 similar rated queries |
| MEDIUM | confidence > 0.6 |
| HARD | confidence > 0.7 **and** the RAG pick is *cheaper* than the tier default (never overrides toward a pricier model) |

**Tier floor (checked before the table above):** RAG may never pick a model ranked below the tier's default in `config.py`'s `MODEL_CAPABILITY` (ranks follow the Phase 4 tier check in `experiments/tier_check/`). It was added because every rating in `query_history` is 5 stars, so RAG can't tell good outcomes from bad ones and was sending MEDIUM queries to `tinyllama`. With the floor, RAG can only keep or upgrade a tier's model; HARD, already the top model, is never downgraded, so the HARD row above effectively never fires.

This is a deliberate design, not an accident: the classifier reads the query's *content*, RAG reads *historical context* for similar queries — RAG complements the classifier, it doesn't replace it. Ratings-less similar queries are excluded from RAG's scoring entirely (an unrated query carries no signal on whether its model performed well); if none of the similar queries have a rating, `get_best_model_for_query` returns `None` and the tier default is used.

**Lifecycle**: `Router()` (and the `SentenceTransformer` embedding model it loads via `RAGSystem`) is instantiated **once**, in `main.py`'s `startup_event`, and stored on `app.state.router` — never per-request or at import time. `routes/route.py` reads it off `app.state` rather than a module-level global, since the handler now lives in a different module than the startup event. After `/route` logs a query via `repositories/query_history_repo.py`'s `insert_query_log()`, it calls `router.rag.store_embedding(query_id, query)` to persist the embedding for future retrieval — wrapped in its own `try/except` so a RAG storage failure never breaks the response.

## Config (`backend/config.py`)

`Config` centralizes env-driven settings (classifier/model names, `DATABASE_PATH`, `FRONTEND_URL` for CORS) and `MODEL_COSTS` holds the per-model $/query estimates. New tunables belong here, not as inline literals in `main.py`.

## Known duplicated constant (frontend/backend drift risk)

The GPT-4 flat-rate cost estimate (`GPT4_FLAT_RATE = 0.03`) is hardcoded in `services/stats_service.py`'s `get_stats()` to compute `cost_saved`. The API only returns that *difference*, not the two raw figures (actual cost vs. hypothetical GPT-4 cost) — the frontend (`CostSavings.tsx`) re-derives both by re-hardcoding the same `0.03` constant client-side. If the rate ever changes, both places need it, and nothing enforces that. Worth exposing the two raw figures from `/stats` directly if this becomes a recurring pain point — hasn't been done since it wasn't asked for yet.

## API contract conventions

- Every endpoint has matching Pydantic models in `schemas.py` — a `*Request` and a `*Response`, even when the request body is trivial.
- Handlers always `try`/`except` into `HTTPException(status_code=..., detail=...)` — no bare exception ever reaches the client.
- `RouteResponse.query_id` is `Optional[int]` (not required) because `log_query` can return `None` on a DB write failure — the frontend already treats a missing id as "nothing to rate yet", don't tighten this to a required field without checking that path.

## CORS

`allow_origin_regex=r"http://localhost:\d+"` deliberately accepts any localhost port in dev, alongside the explicit `Config.FRONTEND_URL` / `http://localhost:3000` allowlist — Vite's dev port shifts when its default (5173) is already taken (e.g. by Docker on this machine), so pinning to one port isn't reliable here.

## Change protocol

**Never edit a file under `backend/` without presenting the exact diff/change and getting explicit confirmation first**, even for a change the frontend clearly needs. This is a hard rule for this project, not a default that yields to convenience.
