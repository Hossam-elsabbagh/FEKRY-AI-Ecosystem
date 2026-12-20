if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
from collections import Counter

from jsonschema import Draft202012Validator, FormatChecker

from scripts.common import RESULTS, ROOT, config, read, write

CONTRACTS = ROOT / "contracts"


def validator(schema):
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def span_matches(text, span):
    start, end = span["start"], span["end"]
    return 0 <= start < end <= len(text) and text[start:end] == span["text"]


def jsonl(path):
    with (ROOT / path).open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if line.strip():
                yield number, json.loads(line)


def validate_recording_prompts(spec, samples, issues):
    check = validator(read(ROOT / spec["schema"]))
    speakers = Counter()
    unique_ids = set()
    speaker_splits = {}
    group_splits = {}
    count = 0
    for number, prompt in jsonl(spec["path"]):
        count += 1
        label = f"{spec['path']} line {number}"
        error = next(check.iter_errors(prompt), None)
        if error:
            issues.append(f"{label}: {error.message}")
            continue
        identifier = prompt["id"]
        if identifier in unique_ids:
            issues.append(f"{label}: duplicate recording prompt ID")
        unique_ids.add(identifier)
        command = samples.get(prompt["linked_command_id"])
        if not command or any(
            command[field] != prompt[key]
            for field, key in (
                ("text", "prompt"),
                ("language_form", "spoken_form"),
                ("group_id", "group_id"),
            )
        ):
            issues.append(f"{label}: linked command does not match the recording prompt")
        slot, split = prompt["speaker_slot"], prompt["collection_split"]
        speakers[slot] += 1
        if speaker_splits.setdefault(slot, split) != split:
            issues.append(f"{label}: speaker slot crosses collection splits")
        if group_splits.setdefault(prompt["group_id"], split) != split:
            issues.append(f"{label}: scenario group crosses collection splits")
    if count != spec["records"]:
        issues.append(f"{spec['path']}: recording prompt count differs from registry")
    if len(speakers) != spec["speaker_slots"] or set(speakers.values()) != {
        spec["prompts_per_speaker"]
    }:
        issues.append(f"{spec['path']}: recording slots do not match the collection plan")
    return count


def validate_custom():
    registry = read(ROOT / "data/manifests/custom_dataset_registry.json")
    all_samples = {}
    issues = []
    for dataset in registry:
        check = validator(read(ROOT / dataset["schema"]))
        files = [
            {"path": dataset["samples"], "records": dataset["illustrative_samples"]},
            *dataset.get("generated_files", []),
        ]
        for file in files:
            file_check = validator(read(ROOT / file["schema"])) if "schema" in file else check
            count = 0
            for number, sample in jsonl(file["path"]):
                count += 1
                error = next(file_check.iter_errors(sample), None)
                label = f"{file['path']} line {number}"
                if error:
                    issues.append(f"{label}: {error.message}")
                    continue
                if sample["id"] in all_samples:
                    issues.append(f"{label}: duplicate ID")
                all_samples[sample["id"]] = sample
                if sample["source"] == "illustrative_synthetic" and (
                    sample["split"] != "unassigned"
                    or sample["review_status"] != "pending_human_review"
                ):
                    issues.append(
                        f"{label}: synthetic fixture must stay unassigned and pending review"
                    )
                text = sample.get("text", sample.get("reference_text", ""))
                if any(not span_matches(text, span) for span in sample.get("entities", [])):
                    issues.append(f"{label}: invalid entity span")
            if count != file["records"]:
                issues.append(f"{file['path']}: example count differs from registry")
    for sample in all_samples.values():
        for field in ("linked_command_id", "linked_conversation_id"):
            identifier = sample.get(field)
            if identifier:
                linked = all_samples.get(identifier)
                if not linked or any(linked[k] != sample[k] for k in ("group_id", "split")):
                    issues.append(f"{sample['id']}: invalid {field}")
                elif (
                    field == "linked_command_id"
                    and sample["id"].startswith(("SYN-PAIR-", "SYN-ROUTE-"))
                    and any(sample[k] != linked[k] for k in ("text", "normalized_text"))
                ):
                    issues.append(f"{sample['id']}: texts differ from linked command")
    prompt_count = sum(
        validate_recording_prompts(dataset["recording_prompts"], all_samples, issues)
        for dataset in registry
        if "recording_prompts" in dataset
    )
    return {
        "datasets": len(registry),
        "examples": len(all_samples),
        "recording_prompts": prompt_count,
        "errors": issues,
    }


def validate_configs():
    routes = set(read(CONTRACTS / "model_routes.json"))
    settings = config("routing")
    specs = config("models")["models"]
    models = {entry["key"] for entry in specs} | {"intent_tfidf"}
    assert set(settings["route_models"]) == routes
    assert 0 <= settings["maximum_escalations"] <= 3 and settings["timeout_ms"] > 0
    assert all(
        set(ids) <= models and set(ids) <= settings["minimum_free_mib"].keys()
        for ids in settings["route_models"].values()
    )
    assert all(set(entry["routes"]) <= routes for entry in specs)
    assert len(specs) == len({entry["id"] for entry in specs})
    datasets = config("datasets")["datasets"]
    assert len(datasets) == len({entry["id"] for entry in datasets})
    for name in ("environment", "evaluation"):
        assert isinstance(config(name), dict)
    for folder, file in (("data", "dataset_registry"), ("models", "model_registry")):
        rows = read(ROOT / folder / "manifests" / f"{file}.json")
        if rows is None:
            continue  # Clean CI checkout can validate configuration without downloads.
        expected = datasets if folder == "data" else specs
        assert {row["id"] for row in rows} == {row["id"] for row in expected}
        for row in rows:
            assert row["bytes"] == sum(item["bytes"] for item in row["files"])
            if folder == "models":
                validator(read(CONTRACTS / "model_metadata.schema.json")).validate(row)


def validate():
    issues = []
    schemas = {
        path.name.removesuffix(".schema.json"): validator(read(path))
        for path in sorted(CONTRACTS.glob("*.schema.json"))
    }
    for name in ("intents", "entities", "dialogue_acts", "model_routes", "action_requirements"):
        schemas[name].validate(read(CONTRACTS / f"{name}.json"))
    examples = list((CONTRACTS / "examples").glob("*.json"))
    for path in examples:
        name, expectation, _ = path.name.split(".")
        if schemas[name].is_valid(read(path)) != (expectation == "valid"):
            issues.append(f"Unexpected validation result: {path.name}")
    for path in (ROOT / "data/manifests").glob("*.schema.json"):
        validator(read(path))
    validate_configs()
    custom = validate_custom()
    issues.extend(custom["errors"])
    report = {
        "status": "PASSED" if not issues else "FAILED",
        "contracts": len(schemas),
        "contract_examples": len(examples),
        "custom": custom,
        "errors": issues,
    }
    write(RESULTS / "contract_validation.json", report)
    print(report)
    return report


if __name__ == "__main__":
    raise SystemExit(validate()["status"] != "PASSED")
