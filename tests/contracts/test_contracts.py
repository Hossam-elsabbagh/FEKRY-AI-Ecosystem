import pytest
from jsonschema import ValidationError

from scripts.common import ROOT, read
from scripts.validate_contracts import (
    CONTRACTS,
    span_matches,
    validate_configs,
    validate_custom,
    validator,
)


@pytest.mark.parametrize(
    "path", sorted((CONTRACTS / "examples").glob("*.json")), ids=lambda p: p.name
)
def test_payload_examples(path):
    name, outcome, _ = path.name.split(".")
    check = validator(read(CONTRACTS / f"{name}.schema.json"))
    if outcome == "valid":
        check.validate(read(path))
    else:
        with pytest.raises(ValidationError):
            check.validate(read(path))


def test_custom_datasets():
    report = validate_custom()
    assert report["datasets"] == 10
    assert report["examples"] > 0
    assert report["errors"] == []


def test_unicode_spans():
    assert span_matches("📅 بكرة", {"start": 2, "end": 6, "text": "بكرة"})
    assert not span_matches("📅 بكرة", {"start": 2, "end": 7, "text": "بكرة"})
    assert not span_matches("📅 بكرة", {"start": -1, "end": 6, "text": "بكرة"})


def test_runtime_and_configuration():
    import sys

    assert sys.version_info >= (3, 11)
    assert (ROOT / "pyproject.toml").is_file()
    validate_configs()
