# ============================================================================
# backend/services/leaderboard_service.py
# ============================================================================
"""Business logic behind /leaderboard — the repository hands back raw
per-model aggregates, this layer turns them into the precision/f1 proxy
scores and ranks them."""

from typing import Any, Dict

from backend.repositories import query_history_repo

MIN_QUERIES_FOR_LEADERBOARD = 10
# A stable code, not display prose — the frontend owns translation of every
# user-facing string (see frontend/src/i18n), so the API returns a reason
# the client can look up rather than baking one language into the response.
INSUFFICIENT_DATA_MESSAGE = "insufficient_data"


def get_leaderboard() -> Dict[str, Any]:
    """
    Per-model performance stats, grouped from query_history.

    "precision" here is a proxy, not classification precision: the share of
    a model's *rated* queries that scored >=4/5. "f1_score" is likewise a
    proxy — there's no ground-truth correct/incorrect label anywhere in the
    schema, so a real F1 (which needs recall against known labels) isn't
    computable. Instead we combine that same precision proxy with a
    "coverage" proxy (share of a model's queries that got rated at all) via
    the standard harmonic-mean formula, so a model rated on only a handful
    of its queries doesn't top the board on a lucky small sample. Both are
    clearly approximations, not the real ML metrics of the same name.
    """
    total = query_history_repo.count_queries()
    if total < MIN_QUERIES_FOR_LEADERBOARD:
        return {"leaderboard": [], "message": INSUFFICIENT_DATA_MESSAGE}

    rows = query_history_repo.fetch_model_aggregates()

    entries = []
    for model, total_queries, rated_queries, good_ratings, avg_rating, avg_cost in rows:
        precision = (good_ratings / rated_queries) if rated_queries else 0.0
        coverage = (rated_queries / total_queries) if total_queries else 0.0
        f1_score = (
            2 * precision * coverage / (precision + coverage)
            if (precision + coverage) > 0 else 0.0
        )

        entries.append({
            "model": model,
            "precision": round(precision, 4),
            "f1_score": round(f1_score, 4),
            "total_queries": total_queries,
            "avg_rating": round(avg_rating or 0, 2),
            "avg_cost": round(avg_cost or 0, 6),
        })

    entries.sort(key=lambda e: e["precision"], reverse=True)
    for i, entry in enumerate(entries, start=1):
        entry["rank"] = i

    return {"leaderboard": entries, "message": None}
