# ============================================================================
# backend/core/limiter.py
# ============================================================================
"""
Shared slowapi Limiter instance.

Lives here (not in main.py) so route modules can import it without a
circular import — main.py imports the route modules, and the route modules
need the same Limiter instance to decorate their endpoints.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
