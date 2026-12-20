"""Evaluate interpretations without trusting model authorization claims."""


def evaluate(result, settings):
    if result.get("unsupported"):
        return "reject_unsupported"
    if result.get("missing_fields") or result.get("ambiguous_fields"):
        return "ask_clarification"
    threshold = settings["confidence_thresholds"].get(result.get("model_id"))
    confidence = result.get("confidence")
    if not result.get("schema_valid") or not result.get("consistent"):
        return "escalate_model"
    if threshold is not None and (confidence is None or confidence < threshold):
        return "escalate_model"
    return "accept_result"
