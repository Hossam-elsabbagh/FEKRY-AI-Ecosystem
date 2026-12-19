from ml.decision_models.dialogue_policy import next_interaction
from ml.decision_models.escalation_policy import next_route
from ml.decision_models.result_evaluator import evaluate
from scripts.common import config
from scripts.phase1_baseline import normalize, slots
from scripts.phase1_media import wake


def test_arabic_spans():
    text = "ابعت لـuser@example.test يوم 12 ديسمبر 09:30"
    assert {k: text[a:b] for k, a, b in slots(text)} == {
        "recipient_email": "user@example.test",
        "time_expression": "09:30",
        "date_expression": "يوم 12 ديسمبر",
    }
    assert not slots("25:77")


def test_dictionary():
    assert normalize("deef 12:30 x@y.com", {"deef": "ضيف"}) == "ضيف 12:30 x@y.com"


def test_trigger():
    assert wake("يا فكري اعرض مهامي") and wake("Ya Fekry")
    assert not wake("فكري") and not wake("يا فكرية")


def test_policies():
    cfg = config("routing")
    cfg["confidence_thresholds"] = {"intent_tfidf": 0.6}
    result = {
        "model_id": "intent_tfidf",
        "schema_valid": True,
        "consistent": True,
        "confidence": 0.59,
    }
    assert evaluate(result, cfg) == "escalate_model"
    assert evaluate(dict(result, missing_fields=["time"]), cfg) == "ask_clarification"
    assert evaluate(dict(result, confidence=0.90, schema_valid=False), cfg) == "escalate_model"
    assert next_interaction("accept_result", "new_request", False, True) == "prepare_preview"
    assert next_interaction("accept_result", "cancel", True, False) == "cancel_action"
    for n, ms in [(1, 1), (0, 2000)]:
        assert next_route(["small_llm"], [], n, ms, cfg, lambda route: ("qwen",)) is None
