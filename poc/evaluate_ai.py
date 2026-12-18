"""Run CPU intent, optional Whisper and Qwen evaluations using existing assets."""

import argparse
import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from poc import arabizi
from scripts.common import CACHE, ROOT, write


def evaluate(workspace, output, include_speech, include_llm):
    from ml.decision_models import text_baseline

    output.mkdir(parents=True, exist_ok=True)
    text_baseline.REPORTS = output
    decision = text_baseline.evaluate(42)
    result = {
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "arabizi": arabizi.evaluate(),
        "intent": {
            key: {metric: model[metric] for metric in ("accuracy", "macro_f1")}
            for key, model in decision["models"].items()
        },
        "entity_span_micro_f1": decision["entity_exact_span_micro_f1"],
        "split_rows": decision["split_rows"],
        "speech": {
            "status": "not_assessed",
            "reason": "Run with --speech and existing Casablanca assets.",
        },
        "llm": {"status": "not_assessed", "reason": "Run with --llm and existing Qwen assets."},
    }
    model = CACHE / "dataset-mission/decision-baseline.joblib"
    if model.is_file():
        result["classifier_bundle_bytes"] = model.stat().st_size

    if include_speech:
        from scripts import mission_asr

        for name, value in {
            "ROOT": workspace,
            "CACHE": workspace / ".cache",
            "RAW": workspace / "data/raw/mission",
            "REPORTS": output,
        }.items():
            setattr(mission_asr, name, value)
        try:
            shutil.copyfile(
                workspace / "reports/download_standard.json", output / "download_standard.json"
            )
            run = mission_asr.evaluate(12, 42, "casablanca", "native")
            result["speech"] = {
                "status": "measured",
                "dataset": run["dataset"],
                "revision": run["revision"],
                "models": run["models"],
                "evidence": "asr_metrics_casablanca.json",
            }
        except (OSError, ValueError, RuntimeError) as error:
            result["speech"] = {
                "status": "not_assessed",
                "reason": str(error).replace(str(workspace), "<asset-workspace>"),
            }

    if include_llm:
        from subprocess import TimeoutExpired

        from scripts.mission_routing_eval import llm_decision

        labels = ["list_tasks", "draft_email", "set_reminder", "unsupported_request"]
        cases = []
        try:
            for text, expected in [
                ("Show my tasks", "list_tasks"),
                ("اكتب ايميل عن المشروع", "draft_email"),
                ("فكرني أذاكر", "set_reminder"),
            ]:
                intent, decision, duration, valid = llm_decision(
                    text, labels, 42, workspace=workspace
                )
                cases.append(
                    {
                        "input": text,
                        "expected": expected,
                        "intent": intent,
                        "decision": decision,
                        "latency_ms": duration,
                        "valid": valid,
                    }
                )
            weights = workspace / "models/quantized/llm/Qwen3-0.6B-Q4_0.gguf"
            result["llm"] = {
                "status": "measured",
                "profile": "three scripted cold-start desktop Qwen cases",
                "cases": cases,
                "valid_outputs": sum(c["valid"] for c in cases),
                "correct_intents": sum(c["intent"] == c["expected"] for c in cases),
                "model_bytes": weights.stat().st_size,
            }
        except (OSError, ValueError, TimeoutExpired) as error:
            result["llm"] = {
                "status": "not_assessed",
                "reason": str(error).replace(str(workspace), "<asset-workspace>"),
            }

    write(output / "ai_summary.json", result)
    print(json.dumps(result, ensure_ascii=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=ROOT / "poc/results")
    parser.add_argument("--speech", action="store_true")
    parser.add_argument("--llm", action="store_true")
    args = parser.parse_args()
    evaluate(args.workspace.resolve(), args.output.resolve(), args.speech, args.llm)


if __name__ == "__main__":
    main()
