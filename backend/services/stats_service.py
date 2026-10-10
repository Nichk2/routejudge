# ============================================================================
# backend/services/stats_service.py
# ============================================================================
"""Business logic behind /stats — repository gives raw aggregates, this
layer derives figures like cost_saved."""

from typing import Any, Dict

from backend.repositories import query_history_repo

# Flat-rate estimate of what a query would have cost on GPT-4, used to derive
# cost_saved. NOTE: the frontend (CostSavings.tsx) independently hardcodes
# this same 0.03 constant to re-derive both raw figures — see backend/CLAUDE.md
# ("Known duplicated constant") for why that hasn't been unified yet.
GPT4_FLAT_RATE = 0.03


def get_stats() -> Dict[str, Any]:
    """Get statistics from the database."""
    raw = query_history_repo.fetch_summary_stats()

    gpt4_cost = raw["total_queries"] * GPT4_FLAT_RATE
    cost_saved = gpt4_cost - raw["total_cost"]

    return {
        "total_queries": raw["total_queries"],
        "avg_latency_ms": raw["avg_latency_ms"],
        "route_distribution": raw["route_distribution"],
        "cost_saved": cost_saved,
        "avg_user_rating": raw["avg_user_rating"],
    }
