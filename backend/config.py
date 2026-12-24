# ============================================================================
# backend/config.py
# ============================================================================
"""
Configuration settings for RouteJudge backend.
"""

import os

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration settings."""
    
    # Model names
    # v3 classifier: Qwen3-1.7B fine-tuned in the retune (training/train_v3.py,
    # Modelfile-v3-qwen3). eval-v1: 78.3% accuracy vs 40.9% for tinyllama-router-v2.
    CLASSIFIER_MODEL = os.getenv("CLASSIFIER_MODEL", "routejudge-qwen3-v3")
    # tinyllama answered only 32% of EASY eval items correctly (Phase 4 tier
    # check, experiments/tier_check/); qwen2.5:3b answered 82%.
    EASY_MODEL = os.getenv("EASY_MODEL", "qwen2.5:3b")
    MEDIUM_MODEL = os.getenv("MEDIUM_MODEL", "qwen2.5:3b")
    HARD_MODEL = os.getenv("HARD_MODEL", "gpt-4")
    
    # Database
    DATABASE_PATH = os.getenv("DATABASE_PATH", "leaderboard.db")
    
    # API
    API_TITLE = "RouteJudge API"
    API_VERSION = "1.0.0"
    API_DESCRIPTION = "Intelligent LLM Routing API"
    
    # CORS
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# Capability rank used by the router's tier floor: RAG may not override the
# classifier's tier default with a model ranked lower. Ranks follow measured
# answer quality (Phase 4 tier check: tinyllama solved 32% of EASY eval items,
# qwen2.5:3b 82% of EASY / 64% of MEDIUM, both ~20% of HARD). Models missing
# here rank 0, so RAG can never route to an unranked model.
MODEL_CAPABILITY = {
    "tinyllama": 1,
    "qwen2.5:3b": 2,
    "gpt-3.5-turbo": 3,
    "gpt-4": 4,
}

# Available models with their costs
MODEL_COSTS = {
    "tinyllama": 0.0001,      # Local, essentially free
    "qwen2.5:3b": 0.0012,     # Local, free but more compute
    "gpt-3.5-turbo": 0.002,   # API
    "gpt-4": 0.03,            # API
}

# Median answer time per model, measured in the Phase 4 tier check on the
# dev Mac (experiments/tier_check/answers_v1.jsonl, 114 answers each).
# None = never measured (the retune made no paid API calls), and the UI
# shows "not measured" instead of inventing a number.
MODEL_LATENCY_MS = {
    "tinyllama": 1100,
    "qwen2.5:3b": 10850,
    "gpt-3.5-turbo": None,
    "gpt-4": None,
}
