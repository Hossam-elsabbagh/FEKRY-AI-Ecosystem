from copy import deepcopy

import pytest

from ml.orchestration.pipeline_router import PipelineRouter
from ml.planning.action_validation import validate_action
from scripts.common import ROOT, config, read
from scripts.validate_contracts import validator


@pytest.fixture
def request_data():
    return read(ROOT / "contracts/examples/routing_input.valid.json")


@pytest.fixture
def router():
    return PipelineRouter(config("routing"))


@pytest.mark.parametrize(
    "adjustment, expected",
    [
        ({}, "rule_based"),
        (
            {
                "text": "What events are on my calendar?",
                "available_models": ["distilbert_multilingual"],
                "free_memory_mib": 900,
            },
            "specialized_nlu",
        ),
        (
            {
                "text": "Draft an email",
                "requires_generation": True,
                "available_models": ["qwen3_0_6b_gguf"],
                "free_memory_mib": 700,
            },
            "small_llm",
        ),
        (
            {
                "text": "",
                "modality": "audio",
                "available_models": ["whisper_base"],
                "free_memory_mib": 600,
            },
            "specialized_nlu",
        ),
        (
            {
                "text": "Do two steps",
                "compound": True,
                "available_models": ["qwen3_0_6b_gguf", "distilbert_multilingual"],
                "free_memory_mib": 1450,
            },
            "hybrid_pipeline",
        ),
        (
            {
                "text": "Do two steps",
                "compound": True,
                "available_models": ["qwen3_0_6b_gguf", "distilbert_multilingual"],
                "free_memory_mib": 1449,
            },
            None,
        ),
        ({"missing_fields": ["date"]}, None),
        ({"ambiguous_fields": ["reference"]}, None),
        ({"unsupported": True}, None),
    ],
)
def test_eligible_routes(router, request_data, adjustment, expected):
    output = router.route({**request_data, **adjustment})
    assert output["selected_route"] == expected
    validator(read(ROOT / "contracts/routing_output.schema.json")).validate(output)


def test_fallback_budget(router, request_data):
    request_data.update(
        text="Remind me to study",
        available_models=["distilbert_multilingual", "qwen3_0_6b_gguf"],
        free_memory_mib=1000,
    )
    routing = router.route(request_data)
    result = {"schema_valid": False, "consistent": True}
    assert router.assess(request_data, result, routing, ["specialized_nlu"], 0, 0)["fallback"] == (
        "small_llm",
        ("qwen3_0_6b_gguf",),
    )
    assert router.assess(request_data, result, routing, [], 1, 0)["decision"] == "ask_clarification"
    assert router.assess(request_data, result, routing, [], 0, 2000)["fallback"] is None
    result["missing_fields"] = ["date"]
    assert router.assess(request_data, result, routing, [], 0, 0)["fallback"] is None


def test_model_claim_cannot_approve_send():
    requirement = read(ROOT / "contracts/action_requirements.json")
    action = read(ROOT / "contracts/examples/action_plan.valid.json")["actions"][0]
    assert validate_action(action, requirement, {"permissions": []}) == "block"
    trusted = {"permissions": ["gmail"]}
    assert validate_action(action, requirement, trusted) == "preview"
    trusted["approval"] = deepcopy(action)
    assert validate_action(action, requirement, trusted) == "validated"
    revised = deepcopy(action)
    revised["parameters"]["email_body"] = "New draft"
    assert validate_action(revised, requirement, trusted) == "preview"
    assert validate_action({**action, "revision": 2}, requirement, trusted) == "preview"
    assert validate_action(action, requirement, {**trusted, "outcome_unknown": True}) == "reconcile"
    assert (
        validate_action(action, requirement, {**trusted, "executed_ids": [action["action_id"]]})
        == "block"
    )


def test_invalid_schedule_needs_clarification():
    rules = read(ROOT / "contracts/action_requirements.json")
    action = {
        "intent": "set_reminder",
        "action_id": "example",
        "revision": 0,
        "parameters": {
            "task_title": "Read",
            "date_expression": "2026-02-30",
            "time_expression": "25:00",
        },
    }
    assert validate_action(action, rules, {}) == "clarify"
    action["parameters"].update(date_expression="2026-12-06", time_expression="20:00")
    assert validate_action(action, rules, {}) == "validated"
