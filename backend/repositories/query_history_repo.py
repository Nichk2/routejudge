# ============================================================================
# backend/repositories/query_history_repo.py
# ============================================================================
"""
Data access for the `query_history` table. The only place in the app that
should hold a raw `sqlite3.connect(...)` call for this table — everything
above this layer (services) works with plain dicts/lists, not SQL.
"""

import sqlite3
from typing import Any, Dict, List, Optional

from backend.repositories.connection import get_connection

# Columns a client may sort by — validated against this before going into an
# f-string ORDER BY (sqlite3 placeholders only bind values, not identifiers).
VALID_HISTORY_SORT_FIELDS = {"id", "query", "difficulty", "model_used", "estimated_cost", "timestamp"}


def init_db() -> None:
    """Initialize the database."""
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS query_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            model_used TEXT,
            user_rating INTEGER,
            latency_ms REAL,
            estimated_cost REAL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def insert_query_log(query: str, difficulty: str, model: str,
                      latency_ms: float, cost: float) -> Optional[int]:
    """Insert a routed query. Returns the new row id, or None on failure."""
    print(f"📝 Attempting to log: {query[:50]}...")
    print(f"   Difficulty: {difficulty}, Model: {model}")

    conn = get_connection()
    c = conn.cursor()

    try:
        c.execute("""
            INSERT INTO query_history (query, difficulty, model_used, latency_ms, estimated_cost)
            VALUES (?, ?, ?, ?, ?)
        """, (query, difficulty, model, latency_ms, cost))

        conn.commit()
        query_id = c.lastrowid
        print(f"✅ Logged successfully! ID: {query_id}")
        conn.close()
        return query_id

    except Exception as e:
        print(f"❌ Error logging: {e}")
        conn.close()
        return None


def fetch_summary_stats() -> Dict[str, Any]:
    """Raw aggregates behind /stats — no derived business figures (e.g. cost_saved)."""
    conn = get_connection()
    c = conn.cursor()

    total = c.execute("SELECT COUNT(*) FROM query_history").fetchone()[0]
    avg_latency = c.execute("SELECT AVG(latency_ms) FROM query_history").fetchone()[0] or 0

    c.execute("""
        SELECT difficulty, COUNT(*)
        FROM query_history
        GROUP BY difficulty
    """)
    distribution = dict(c.fetchall())

    avg_rating = c.execute(
        "SELECT AVG(user_rating) FROM query_history WHERE user_rating IS NOT NULL"
    ).fetchone()[0] or 0

    total_cost = c.execute("SELECT SUM(estimated_cost) FROM query_history").fetchone()[0] or 0

    conn.close()

    return {
        "total_queries": total,
        "avg_latency_ms": avg_latency,
        "route_distribution": distribution,
        "avg_user_rating": avg_rating,
        "total_cost": total_cost,
    }


def fetch_history(page: int, page_size: int, search: Optional[str] = None,
                   difficulty: Optional[str] = None, sort_by: str = "timestamp",
                   sort_order: str = "desc") -> Dict[str, Any]:
    """Filtered, sorted, paginated slice of query_history."""
    sort_by = sort_by if sort_by in VALID_HISTORY_SORT_FIELDS else "timestamp"
    sort_order = "ASC" if sort_order.lower() == "asc" else "DESC"

    conn = get_connection()
    c = conn.cursor()

    where_clauses: List[str] = []
    params: List[Any] = []

    if search:
        where_clauses.append("query LIKE ?")
        params.append(f"%{search}%")

    if difficulty:
        where_clauses.append("difficulty = ?")
        params.append(difficulty)

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    total = c.execute(f"SELECT COUNT(*) FROM query_history {where_sql}", params).fetchone()[0]

    offset = (page - 1) * page_size
    rows = c.execute(f"""
        SELECT id, query, difficulty, model_used, user_rating, latency_ms, estimated_cost, timestamp
        FROM query_history
        {where_sql}
        ORDER BY {sort_by} {sort_order}
        LIMIT ? OFFSET ?
    """, params + [page_size, offset]).fetchall()

    conn.close()

    items = [
        {
            "id": row[0],
            "query": row[1],
            "difficulty": row[2],
            "model_used": row[3],
            "user_rating": row[4],
            "latency_ms": row[5],
            "estimated_cost": row[6],
            "timestamp": row[7],
        }
        for row in rows
    ]

    return {"items": items, "total": total}


def count_queries() -> int:
    conn = get_connection()
    c = conn.cursor()
    total = c.execute("SELECT COUNT(*) FROM query_history").fetchone()[0]
    conn.close()
    return total


def fetch_model_aggregates() -> List[sqlite3.Row]:
    """Per-model rollups behind /leaderboard — scoring itself is the service's job."""
    conn = get_connection()
    c = conn.cursor()

    rows = c.execute("""
        SELECT
            model_used,
            COUNT(*) AS total_queries,
            SUM(CASE WHEN user_rating IS NOT NULL THEN 1 ELSE 0 END) AS rated_queries,
            SUM(CASE WHEN user_rating >= 4 THEN 1 ELSE 0 END) AS good_ratings,
            AVG(user_rating) AS avg_rating,
            AVG(estimated_cost) AS avg_cost
        FROM query_history
        WHERE model_used IS NOT NULL
        GROUP BY model_used
    """).fetchall()
    conn.close()

    return rows


def query_exists(query_id: int) -> bool:
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id FROM query_history WHERE id = ?", (query_id,))
    exists = c.fetchone() is not None
    conn.close()
    return exists


def update_rating(query_id: int, rating: int) -> None:
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        UPDATE query_history
        SET user_rating = ?
        WHERE id = ?
    """, (rating, query_id))
    conn.commit()
    conn.close()
