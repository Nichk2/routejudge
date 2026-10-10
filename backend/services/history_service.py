# ============================================================================
# backend/services/history_service.py
# ============================================================================
"""Business logic behind /history. Currently a thin pass-through to the
repository — kept as its own service so routes never call repositories
directly, and so filtering/sorting rules can grow here later."""

from typing import Any, Dict, Optional

from backend.repositories import query_history_repo


def get_history(page: int, page_size: int, search: Optional[str] = None,
                 difficulty: Optional[str] = None, sort_by: str = "timestamp",
                 sort_order: str = "desc") -> Dict[str, Any]:
    return query_history_repo.fetch_history(
        page=page,
        page_size=page_size,
        search=search,
        difficulty=difficulty,
        sort_by=sort_by,
        sort_order=sort_order,
    )
