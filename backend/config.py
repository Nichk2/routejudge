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
    CLASSIFIER_MODEL = os.getenv("CLASSIFIER_MODEL", "tinyllama-router-v2")
    EASY_MODEL = os.getenv("EASY_MODEL", "tinyllama")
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

# Available models with their costs
MODEL_COSTS = {
    "tinyllama": 0.0001,      # Local, essentially free
    "qwen2.5:3b": 0.0012,     # Local, free but more compute
    "gpt-3.5-turbo": 0.002,   # API
    "gpt-4": 0.03,            # API
}