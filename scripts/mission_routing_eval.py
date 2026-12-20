"""Compare three routing paths on identical grouped synthetic commands."""

import hashlib
import json
import subprocess
from collections import defaultdict
from time import perf_counter

import joblib
import numpy as np

from ml.decision_models.text_baseline import dataset, route
from ml.preprocessing.text.egyptian import normalize
from scripts.common import CACHE, ROOT, write
from scripts.mission_sources import REPORTS

DECISIONS = ("accept_result", "ask_clarification", "reject_unsupported")


def select_cases(rows, seed, count):
    partitions = defaultdict(list)
    for row in rows:
        if row["expected_decision"] in DECISIONS:
            partitions[row["expected_decision"]].append(row)
    for partition in partitions.values():
        partition.sort(key=lambda row: hashlib.sha256(f"{seed}:{row['id']}".encode()).digest())
    cases = []
    seen_groups = set()
    while len(cases) < count:
        previous_count = len(cases)
        for decision in DECISIONS:
            row = next(
                (row for row in partitions[decision] if row["group_id"] not in seen_groups), None
            )
            if row and len(cases) < count:
                cases.append(row)
                seen_groups.add(row["group_id"])
        if len(cases) == previous_count:
            break
    return cases


def llm_decision(text, labels, seed, *, workspace=ROOT):
    cache = CACHE if workspace == ROOT else workspace / ".cache"
    executable = cache / "smoke/llama-cpp/llama-completion.exe"
    weights = workspace / "models/quantized/llm/Qwen3-0.6B-Q4_0.gguf"
    if not executable.is_file() or not weights.is_file():
        raise ValueError("Pinned llama.cpp executable and Qwen3 GGUF are required")
    quoted = lambda value: json.dumps(json.dumps(value))
    grammar = "\n".join(
        [
            'root ::= "{" "\\"intent\\"" ":" intent "," "\\"decision\\"" ":" decision "}"',
            "intent ::= " + " | ".join(map(quoted, labels)),
            "decision ::= " + " | ".join(map(quoted, DECISIONS)),
        ]
    )
    prompt = (
        "<|im_start|>system\nClassify the user utterance using one supported intent label. "
        "Return accept_result if it is actionable, ask_clarification if a required detail is missing, "
        "or reject_unsupported for out of scope. This is a simulation.\n"
        f"Labels: {', '.join(labels)}.<|im_end|>\n<|im_start|>user\n{text}<|im_end|>\n"
        "<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )
    start = perf_counter()
    result = subprocess.run(
        [
            str(executable),
            "-m",
            str(weights),
            "-p",
            prompt,
            "-c",
            "1024",
            "-t",
            "2",
            "-ngl",
            "0",
            "-no-cnv",
            "--no-display-prompt",
            "--no-warmup",
            "--temp",
            "0",
            "--seed",
            str(seed),
            "--grammar",
            grammar,
            "-n",
            "50",
        ],
        cwd=executable.parent,
        input="",
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
        check=False,
    )
    elapsed = (perf_counter() - start) * 1000
    for line in result.stdout.splitlines():
        if not result.returncode and '{"intent"' in line:
            try:
                parsed, _ = json.JSONDecoder().raw_decode(line[line.index('{"intent"') :])
                return parsed["intent"], parsed["decision"], elapsed, True
            except (ValueError, KeyError):
                break
    return None, "ask_clarification", elapsed, False


def evaluate(seed=42, count=12):
    bundle = joblib.load(CACHE / "dataset-mission/decision-baseline.joblib")
    if bundle["seed"] != seed:
        raise ValueError("Train the baseline with the requested seed first")
    model = bundle["model"]
    labels = model.classes_.tolist()
    observations = defaultdict(list)
    cases = select_cases(dataset(seed)["test"], seed, count)
    for row in cases:
        text = row["text"]
        start = perf_counter()
        probability = model.predict_proba([normalize(text, "nlu")])[0]
        intent = labels[int(probability.argmax())]
        confidence = float(probability.max())
        light = route(text, intent, confidence, bundle["threshold"])
        light_decision = {
            "clarification": "ask_clarification",
            "unsupported_request": "reject_unsupported",
        }.get(light["selected_model"], "accept_result")
        light_ms = (perf_counter() - start) * 1000
        llm_intent, llm_high_level, llm_ms, valid = llm_decision(text, labels, seed)
        fallback = confidence < bundle["threshold"] or light["selected_model"] == "local_llm"
        hybrid_intent, hybrid_decision = intent, light_decision
        if fallback and valid and llm_intent in labels:
            hybrid_intent = llm_intent
            guarded = route(text, llm_intent, 1.0, bundle["threshold"])
            hybrid_decision = (
                "ask_clarification"
                if guarded["selected_model"] == "clarification"
                else llm_high_level
            )
        predictions = {
            "lightweight": (intent, light_decision, light_ms, False, True),
            "llm_only": (llm_intent, llm_high_level, llm_ms, True, valid),
            "hierarchical": (
                hybrid_intent,
                hybrid_decision,
                light_ms + (llm_ms if fallback else 0),
                fallback,
                valid if fallback else True,
            ),
        }
        for variant, (candidate, decision, ms, invoked, parsed) in predictions.items():
            observations[variant].append(
                (
                    candidate == row["intents"][0],
                    decision == row["expected_decision"],
                    ms,
                    invoked,
                    parsed,
                )
            )
        print(f"Compared {row['id']}", flush=True)
    metrics = {}
    for name, results in observations.items():
        intent, decision, latency, invoked, parsed = map(np.array, zip(*results))
        metrics[name] = {
            "intent_accuracy": float(intent.mean()),
            "decision_accuracy": float(decision.mean()),
            "joint_intent_decision_accuracy": float((intent & decision).mean()),
            "median_ms": float(np.median(latency)),
            "p95_ms": float(np.percentile(latency, 95)),
            "llm_invocation_rate": float(invoked.mean()),
            "valid_outputs": int(parsed.sum()),
        }
    report = {
        "rows": len(cases),
        "seed": seed,
        "models": metrics,
        "scope": "Desktop simulated decision comparison on a synthetic grouped pilot. LLM times include cold startup. No services execute.",
    }
    write(REPORTS / "routing_comparison.json", report)
    return report
