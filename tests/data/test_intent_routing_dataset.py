"""Checks for the synthetic benchmark builder and canonical exports."""

from collections import Counter

from scripts.build_intent_routing_dataset import (
    COMPLEXITY,
    DEFAULT,
    SPLITS,
    allocate,
    dataset_inputs,
    fingerprint,
    make_schedule,
    near_duplicates,
    policies,
    spans,
    validate,
)
from scripts.common import read


def test_dataset_quotas_and_split_stratification():
    features, templates = dataset_inputs()
    allocation = allocate(features)
    schedule = make_schedule(features, allocation)
    assert Counter(split for _, split, _, _ in schedule) == SPLITS
    assert Counter(complexity for _, _, _, complexity in schedule) == COMPLEXITY
    assert all(len(set(variants)) == 3 for variants in templates.values())
    assert all(
        all(count for count in split_counts.values()) for split_counts in allocation.values()
    )


def test_entity_offsets_preserve_original_text():
    text, entities = spans(
        "فكرني بـ{item} {when}",
        {
            "item": ("الاجتماع", "meeting", "activity"),
            "when": ("٨", {"hour_12": 8}, "time_expression"),
        },
    )
    assert all(text[item["start"] : item["end"]] == item["text"] for item in entities)
    assert fingerprint("الساعة ٨؟") == fingerprint("الساعة 8")


def test_routing_distinguishes_unsupported_and_confirmation():
    features, _ = dataset_inputs()
    unsupported = policies("music", features["music"], "simple", "شغل موسيقى", None)
    assert unsupported["tool"] is None and unsupported["route"] == "unsupported_handler"
    event = policies("calendar", features["calendar"], "simple", "ضيف الاجتماع", None)
    assert event["required_permissions"] == ["calendar"]
    assert event["requires_confirmation"]
    assert event["expected_behavior"] == "ask_clarification"


def test_near_duplicate_candidates_can_cross_splits():
    rows = [
        {"id": "a", "text": "Please add this task for Friday", "split": "train"},
        {"id": "b", "text": "Pleese add this task for Friday", "split": "test"},
    ]
    assert near_duplicates(rows) == [("a", "b")]


def test_canonical_release_when_generated():
    import json

    import pytest

    path = DEFAULT / "fekry_dataset_30000.jsonl"
    if not path.is_file():
        pytest.skip("Build the local benchmark before running export checks.")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    features, _ = dataset_inputs()
    schema = read(DEFAULT / "annotations/dataset_schema.json")
    findings = validate(rows, features, schema)
    assert findings["normalized_duplicates"] == 0
    assert findings["semantic_group_split_conflicts"] == 0
