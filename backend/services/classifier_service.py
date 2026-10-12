# ============================================================================
# backend/services/classifier_service.py
# ============================================================================
"""
Classifier wrapper for the fine-tuned TinyLlama model.
"""

import logging
import math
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

# re.search returns the label that appears FIRST in the output. The previous
# loop checked EASY, then MEDIUM, then HARD, so an output like "MEDIUM\nEASY"
# came back as EASY regardless of what the model actually said first.
_LABEL_RE = re.compile(r"EASY|MEDIUM|HARD")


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
        Tuple of (difficulty, confidence, latency_ms). confidence is the
        model's own probability for the label it produced (from token
        logprobs), or 0.0 when the label is a fallback rather than a model
        output.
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
            },
            logprobs=True,
        )

        latency = (time.time() - start_time) * 1000

        # Extract label
        label = response["message"]["content"].strip().upper()
        match = _LABEL_RE.search(label)
        if match:
            return match.group(0), _label_probability(response), latency

        logger.warning(
            "Classifier returned unrecognized label %r for query %r — falling back to MEDIUM",
            label, _sanitize_for_log(query),
        )
        return "MEDIUM", 0.0, latency  # Fallback: not a model judgment

    except Exception:
        logger.exception(
            "Classifier call failed for query %r — falling back to MEDIUM",
            _sanitize_for_log(query),
        )
        return "MEDIUM", 0.0, 0


def _label_probability(response) -> float:
    """
    Probability the model assigned to the label it generated: exp of the sum
    of the generated tokens' log-probabilities. Replaces a hardcoded 0.85,
    which reported the same certainty for every query.
    """
    tokens = getattr(response, "logprobs", None) or []
    if not tokens:
        return 0.0  # older Ollama without logprobs: no real confidence available
    return round(math.exp(sum(t.logprob for t in tokens)), 4)
