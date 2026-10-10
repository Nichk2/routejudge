# ============================================================================
# backend/services/classifier_service.py
# ============================================================================
"""
Classifier wrapper for the fine-tuned TinyLlama model.
"""

import logging
import ollama
import re
import time
from typing import Tuple

from backend.config import Config
from backend.core.prompts import CLASSIFIER_SYSTEM_PROMPT, build_classifier_prompt

logger = logging.getLogger(__name__)

# Strips control/whitespace chars (newlines, carriage returns, tabs, etc.)
# that could otherwise forge fake log lines when a raw query is logged.
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]+")


def _sanitize_for_log(text: str, max_len: int = 200) -> str:
    """Collapse control characters and cap length before a query touches a log line."""
    cleaned = _CONTROL_CHARS_RE.sub(" ", text).strip()
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len] + "…"
    return cleaned


def classify_query(query: str) -> Tuple[str, float, float]:
    """
    Classify a query as EASY, MEDIUM, or HARD.

    Args:
        query: The user's query

    Returns:
        Tuple of (difficulty, confidence, latency_ms)
    """
    try:
        start_time = time.time()

        # Call the fine-tuned classifier (default: tinyllama-router-v2).
        # System/user split + <query> delimiter keeps the untrusted query
        # text out of the instruction channel — see backend/core/prompts.py.
        response = ollama.chat(
            model=Config.CLASSIFIER_MODEL,
            messages=[
                {"role": "system", "content": CLASSIFIER_SYSTEM_PROMPT},
                {"role": "user", "content": build_classifier_prompt(query)},
            ],
            options={
                "temperature": 0.0,
                "num_predict": 5
            }
        )

        latency = (time.time() - start_time) * 1000

        # Extract label
        label = response["message"]["content"].strip().upper()

        # Validate
        valid_labels = ["EASY", "MEDIUM", "HARD"]
        for valid in valid_labels:
            if valid in label:
                # Simple confidence estimate
                confidence = 0.85  # Default
                return valid, confidence, latency

        logger.warning(
            "Classifier returned unrecognized label %r for query %r — falling back to MEDIUM",
            label, _sanitize_for_log(query),
        )
        return "MEDIUM", 0.70, latency  # Fallback

    except Exception:
        logger.exception(
            "Classifier call failed for query %r — falling back to MEDIUM",
            _sanitize_for_log(query),
        )
        return "MEDIUM", 0.50, 0
