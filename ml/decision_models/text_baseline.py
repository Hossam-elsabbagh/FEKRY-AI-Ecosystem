"""Run grouped FEKRY intent and escalation baselines before neural training."""

import json
import re
from collections import defaultdict
from time import perf_counter

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

from ml.preprocessing.splits import group_splits
from ml.preprocessing.text.egyptian import detected_script, normalize
from scripts.common import CACHE, ROOT, config, read, write
from scripts.mission_sources import REPORTS

COMMANDS = ROOT / "data/custom/commands"
ENTITY_PATTERNS = {
    "time_expression": re.compile(r"(?<!\w)[0-9٠-٩]{1,2}:[0-9٠-٩]{2}(?!\w)"),
    "recipient_email": re.compile(r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", re.IGNORECASE),
    "date_expression": re.compile(
        r"\b(?:بكرا|بكرة|النهارده|غدا|اليوم|today|tomorrow|yesterday)\b", re.IGNORECASE
    ),
    "account_type": re.compile(r"\b(?:Gmail|Google Calendar|Spotify|YouTube)\b", re.IGNORECASE),
}


def entities(text):
    return [
        {"type": kind, "start": match.start(), "end": match.end(), "text": match[0]}
        for kind, pattern in ENTITY_PATTERNS.items()
        for match in pattern.finditer(text)
    ]


def route(text, intent, confidence, threshold, slots=None):
    requirements = read(ROOT / "contracts/action_requirements.json")
    found = entities(text)
    values = {entity["type"]: entity["text"] for entity in found}
    values.update(slots or {})
    spec = requirements.get(intent, {})
    missing = [name for name in spec.get("required_fields", []) if name not in values]
    multiple = bool(re.search(r"(?:\band then\b|وبعد كده|وبعدين)", text, re.IGNORECASE))
    if intent == "unsupported_request" and confidence >= threshold:
        selected, reason = "unsupported_request", "Classifier identified an unsupported request"
    elif confidence < threshold:
        selected, reason = "clarification", "Confidence below validation threshold"
    elif multiple:
        selected, reason = "local_llm", "The utterance requests multiple steps; propose a plan only"
    elif missing:
        selected, reason = "clarification", "Required slots are missing"
    elif intent in {"draft_email", "edit_email", "generate_study_plan", "modify_study_plan"}:
        selected, reason = (
            "specialized_model",
            "Use a task-specific local generation or planning stage",
        )
    else:
        selected, reason = "deterministic", "Required slots are available"
    return {
        "intent": intent,
        "entities": found,
        "confidence": confidence,
        "script": detected_script(text),
        "selected_model": selected,
        "routing_reason": reason,
        "missing_fields": missing,
        "confirmation_required": spec.get("confirmation_required", False),
        "execution": "simulation_only",
    }


def dataset(seed):
    rows = [
        json.loads(line)
        for file in sorted(COMMANDS.glob("synthetic-*.jsonl"))
        for line in file.read_text(encoding="utf-8").splitlines()
        if line
    ]
    groups = defaultdict(set)
    for row in rows:
        groups[row["intents"][0]].add(row["group_id"])
    assignments = group_splits(groups, seed)
    return {
        split: [row for row in rows if assignments[row["group_id"]] == split]
        for split in ("train", "validation", "test")
    }


def inputs(rows):
    return [normalize(row["text"], "nlu") for row in rows], [row["intents"][0] for row in rows]


def selective_threshold(probabilities, expected, target):
    strongest = probabilities.max(axis=1)
    correct = expected == probabilities.argmax(axis=1)
    for threshold in np.arange(0.30, 1.00, 0.05):
        retained = strongest >= threshold
        if retained.any() and correct[retained].mean() >= target:
            return float(threshold)
    return 1.0


def evaluate(seed=42):
    settings = config("training")["decision"]
    rows = dataset(seed)
    train_x, train_y = inputs(rows["train"])
    validation_x, validation_y = inputs(rows["validation"])
    test_x, test_y = inputs(rows["test"])
    results = {}
    classifiers = {
        "logistic_regression": LogisticRegression(max_iter=250, random_state=seed),
        "linear_svm": LinearSVC(random_state=seed),
    }
    for name, classifier in classifiers.items():
        model = make_pipeline(
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(2, 5),
                max_features=settings["max_features"],
                dtype=np.float64,
            ),
            classifier,
        )
        start = perf_counter()
        model.fit(train_x, train_y)
        seconds = perf_counter() - start
        start = perf_counter()
        prediction = model.predict(test_x)
        ms_per_example = (perf_counter() - start) * 1000 / len(test_x)
        labels = sorted(set(test_y))
        results[name] = {
            "accuracy": accuracy_score(test_y, prediction),
            "macro_f1": f1_score(test_y, prediction, average="macro"),
            "classification_report": classification_report(
                test_y, prediction, output_dict=True, zero_division=0
            ),
            "confusion_labels": labels,
            "confusion_matrix": confusion_matrix(test_y, prediction, labels=labels).tolist(),
            "training_seconds": seconds,
            "batched_prediction_ms_per_row": ms_per_example,
        }
        if name != "logistic_regression":
            continue
        lookup = {intent: index for index, intent in enumerate(model.classes_)}
        calibration = model.predict_proba(validation_x)
        threshold = selective_threshold(
            calibration, np.array([lookup[x] for x in validation_y]), settings["target_precision"]
        )
        probabilities = model.predict_proba(test_x)
        confidence = probabilities.max(axis=1)
        accepted = confidence >= threshold
        result = results[name]
        result.update(
            confidence_threshold=threshold,
            test_coverage=float(accepted.mean()),
            test_selective_accuracy=float(
                np.mean(prediction[accepted] == np.array(test_y)[accepted])
            )
            if accepted.any()
            else None,
            test_multiclass_brier=float(
                np.mean(
                    np.sum(
                        (probabilities - np.eye(len(lookup))[[lookup[y] for y in test_y]]) ** 2,
                        axis=1,
                    )
                )
            ),
        )
        result["macro_f1_by_language"] = {}
        for form in sorted({row["language_form"] for row in rows["test"]}):
            indices = [i for i, row in enumerate(rows["test"]) if row["language_form"] == form]
            result["macro_f1_by_language"][form] = f1_score(
                [test_y[i] for i in indices], prediction[indices], average="macro", zero_division=0
            )
        destination = CACHE / "dataset-mission" / "decision-baseline.joblib"
        destination.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": model, "threshold": threshold, "seed": seed}, destination)
    hits = gold = predicted = 0
    for row in rows["test"]:
        span_key = lambda entity: (entity["type"], entity["start"], entity["end"])
        reference = {span_key(entity) for entity in row["entities"]}
        found = {span_key(entity) for entity in entities(row["text"])}
        hits += len(reference & found)
        gold += len(reference)
        predicted += len(found)
    summary = {
        "seed": seed,
        "source": "FEKRY synthetic command fixtures; pending human review",
        "split_rows": {name: len(items) for name, items in rows.items()},
        "split_groups": {
            name: len({row["group_id"] for row in items}) for name, items in rows.items()
        },
        "entity_exact_span_micro_f1": 2 * hits / (gold + predicted),
        "models": results,
    }
    write(REPORTS / "decision_model_metrics.json", summary)
    return summary
