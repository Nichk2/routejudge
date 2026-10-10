# ============================================================================
# backend/repositories/connection.py
# ============================================================================
"""SQLite connection helper — the one place repositories get a connection from."""

import sqlite3

from backend.config import Config


def get_connection() -> sqlite3.Connection:
    return sqlite3.connect(Config.DATABASE_PATH)
