import json

from ml.orchestration.pipeline_router import PipelineRouter
from scripts.common import ROOT, config, read
from scripts.phase1_baseline import OUT, normalize, slots
from scripts.validate_contracts import validator


def interpret(text, free_mib=128, available=(), pending=False, generation=False, elapsed_ms=0):
    """Preview only. No model output can authorize an action."""
    settings = config("routing")
    settings["confidence_thresholds"] = {"intent_tfidf": 0.60}
    router = PipelineRouter(settings)
    request = read(ROOT / "contracts/examples/routing_input.valid.json")
    request.update(
        text=text,
        free_memory_mib=free_mib,
        available_models=list(available),
        pending_action=pending,
        requires_generation=generation,
    )
    route = router.route(request)
    preview = {"route": route}
    if route["selected_route"] == "rule_based":
        preview["intent"] = "list_tasks"
    if route["selected_route"] != "lightweight_ml":
        return preview
    import joblib

    model = joblib.load(OUT / "logistic.joblib")
    probs = model.predict_proba([text])[0]
    intent = str(model.classes_[probs.argmax()])
    extracted = {k: text[a:b] for k, a, b in slots(text)}
    mandatory = {"set_reminder": ["time_expression"], "request_send_email": ["recipient_email"]}
    missing = [key for key in mandatory.get(intent, []) if key not in extracted]
    payload = {
        "intents": [{"name": intent, "confidence": float(probs.max())}],
        "entities": extracted,
        "spans": [{"type": k, "start": a, "end": b, "text": text[a:b]} for k, a, b in slots(text)],
        "dialogue_act": request["dialogue_act"],
        "ambiguous_references": [],
        "missing_information": [
            {"field": k, "reason": "Required field absent", "question": f"Please supply {k}"}
            for k in missing
        ],
    }
    preview["nlu"] = payload
    result = {
        "model_id": "intent_tfidf",
        "confidence": float(probs.max()),
        "schema_valid": validator(read(ROOT / "contracts/nlu_output.schema.json")).is_valid(
            payload
        ),
        "consistent": bool(text.strip()),
        "unsupported": intent == "unsupported_request",
        "missing_fields": missing,
        "confirmation_required": intent
        in {"request_send_email", "disconnect_account", "delete_preference", "disable_memory"},
    }
    preview.update(
        intent=intent,
        confidence=result["confidence"],
        entities=extracted,
        normalized=normalize(text, read(OUT / "lexicon.json")),
        evaluation=router.assess(request, result, route, ["lightweight_ml"], 0, elapsed_ms),
    )
    return preview


if __name__ == "__main__":
    import sys

    print(json.dumps(interpret(sys.argv[1], available=["intent_tfidf"]), indent=2))
