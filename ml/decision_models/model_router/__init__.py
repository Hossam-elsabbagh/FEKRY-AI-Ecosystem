"""Deterministic Phase 01 route preferences."""

import re

FAST_PATH = re.compile(r"(?:list (?:my )?tasks|show (?:my )?tasks|اعرض مهامي)[.!]?", re.IGNORECASE)


def preferences(request):
    if request["modality"] != "text":
        return ("specialized_nlu",)
    text = request.get("normalized_text") or request["text"]
    if request["compound"]:
        return ("hybrid_pipeline", "advanced_llm")
    if request["requires_generation"]:
        return ("small_llm", "advanced_llm")
    if (
        not request["requires_context"]
        and not request["pending_action"]
        and FAST_PATH.fullmatch(text.strip())
    ):
        return ("rule_based",)
    return ("lightweight_ml", "specialized_nlu", "small_llm", "advanced_llm")
