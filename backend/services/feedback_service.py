# ============================================================================
# backend/services/feedback_service.py
# ============================================================================

from backend.repositories import query_history_repo


def submit_feedback(query_id: int, rating: int) -> bool:
    """Record a rating for an existing query. Returns False if the query id doesn't exist."""
    if not query_history_repo.query_exists(query_id):
        return False

    query_history_repo.update_rating(query_id, rating)
    return True
