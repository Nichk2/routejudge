# ============================================================================
# backend/services/router_service.py
# ============================================================================

from typing import Any, Dict

from backend.config import Config, MODEL_CAPABILITY, MODEL_COSTS
from backend.core.rag import RAGSystem
from backend.services.classifier_service import classify_query

# RAG override policy — how much historical evidence it takes to trust the
# RAG recommendation over the classifier's tier-default model. Stricter for
# EASY (don't casually upgrade cheap queries to a paid model), most
# permissive for MEDIUM (the "gray zone" where RAG is most useful), and
# HARD requires the RAG pick to actually be cheaper than the tier default —
# it never overrides toward a *more* expensive model.
#
# Tier floor (applies to every tier, checked first): RAG may never pick a model
# ranked below the classifier's tier default (MODEL_CAPABILITY). Ratings in
# query_history are all 5 stars, so RAG cannot tell good outcomes from bad ones
# and used to send MEDIUM queries to tinyllama. With the floor, RAG can only
# keep or upgrade the tier's model; in particular HARD (already the top model)
# is never downgraded.
EASY_MIN_CONFIDENCE = 0.8
EASY_MIN_SUPPORT = 3
MEDIUM_MIN_CONFIDENCE = 0.6
HARD_MIN_CONFIDENCE = 0.7


class Router:
    """
    Intelligent router that combines the classifier (content) with RAG
    (historical context) to make a routing decision.
    """

    def __init__(self):
        self.rag = RAGSystem()

    def route(self, query: str) -> Dict[str, Any]:
        """
        Route a query to the best model.

        Steps:
        1. Classify difficulty (EASY/MEDIUM/HARD) — this never changes.
        2. Start from the tier's default model.
        3. Ask RAG for the best model among similar past queries.
        4. Override the default only if the tier's confidence/support bar
           (and, for HARD, a cost check) is cleared.
        """
        # Step 1: Classify
        difficulty, confidence, latency_ms = classify_query(query)

        default_model = {
            "EASY": Config.EASY_MODEL,
            "MEDIUM": Config.MEDIUM_MODEL,
            "HARD": Config.HARD_MODEL,
        }[difficulty]

        # Step 2: RAG retrieval
        rag_recommendation = self.rag.get_best_model_for_query(query)

        # Step 3: Tiered override policy
        model = default_model
        reason = f"{difficulty} query → {default_model} (classifier)"
        # Machine-readable twin of `reason`, so the frontend can explain the
        # decision in the user's language instead of showing this English string.
        reason_code = "classifier"
        rag_used = False
        rag_support = None
        rag_confidence = None

        if rag_recommendation:
            rag_model = rag_recommendation["model"]
            rag_confidence = rag_recommendation["confidence"]
            support = rag_recommendation["similar_queries_used"]
            rag_support = support
            below_floor = MODEL_CAPABILITY.get(rag_model, 0) < MODEL_CAPABILITY.get(default_model, 0)

            if below_floor:
                # Tier floor: keep the classifier's tier default.
                reason_code = "tier_floor"

            elif difficulty == "EASY":
                if rag_confidence > EASY_MIN_CONFIDENCE and support >= EASY_MIN_SUPPORT:
                    model, rag_used = rag_model, True

            elif difficulty == "MEDIUM":
                if rag_confidence > MEDIUM_MIN_CONFIDENCE:
                    model, rag_used = rag_model, True

            elif difficulty == "HARD":
                default_cost = MODEL_COSTS.get(default_model, float("inf"))
                rag_cost = rag_recommendation["avg_cost"]
                if rag_confidence > HARD_MIN_CONFIDENCE and rag_cost < default_cost:
                    model, rag_used = rag_model, True

            if rag_used:
                reason_code = "history"
                reason = (
                    f"RAG: {support} similar {difficulty} queries favor {rag_model} "
                    f"(confidence {rag_confidence:.0%})"
                )

        return {
            "model": model,
            "difficulty": difficulty,
            "confidence": confidence,
            "reason": reason,
            "reason_code": reason_code,
            "rag_support": rag_support,
            "rag_confidence": rag_confidence,
            "rag_used": rag_used,
            "latency_ms": latency_ms,
        }
