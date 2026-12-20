"""Render the academic report from the executed software and AI results."""

import argparse
from pathlib import Path

from scripts.common import ROOT, read, write


def render(output, destination):
    measured = read(output / "results.json")
    ai = read(output / "ai_summary.json", {})
    routing, safety, tests = (measured[k] for k in ("routing", "safety", "tests"))
    test_cov = tests["core_line_coverage"]
    speech = ai.get("speech", {})
    base = speech.get("models", {}).get("whisper-base", {}).get("metrics", {}).get("all")
    intent = ai.get("intent", {}).get("logistic_regression")
    llm = ai.get("llm", {})
    arabizi = ai.get("arabizi")
    intent_text = (
        f"{intent['macro_f1']:.3f} macro-F1 on {ai['split_rows']['test']} synthetic commands"
        if intent
        else "No measurement"
    )
    speech_text = (
        f"{base['wer']:.1%} WER and {base['cer']:.1%} CER on {base['clips']} Casablanca clips"
        if base
        else "No measurement"
    )
    llm_text = (
        f"{llm['valid_outputs']}/{len(llm['cases'])} valid outputs and {llm['correct_intents']}/{len(llm['cases'])} correct intents"
        if llm.get("status") == "measured"
        else "No measurement"
    )
    arabizi_text = (
        f"{arabizi['cer']:.1%} CER across {arabizi['held_out']} synthetic pairs"
        if arabizi
        else "No measurement"
    )
    rows = [
        (
            "Deterministic routing",
            "Match all scenario expectations",
            f"{routing['passed']}/{routing['total']}",
            "Yes" if routing["passed"] == routing["total"] else "No",
            "routing_results.csv",
        ),
        (
            "Offline persistence and dependent steps",
            "Completed task survives reopen",
            f"{measured['persistence']['records']} completed task after reopen",
            "Yes" if measured["persistence"]["passed"] else "No",
            "cli_smoke.json",
        ),
        (
            "Gateway safety and recovery",
            "Match all observed outcomes and call counts",
            f"{safety['passed']}/{safety['total']}",
            "Yes" if safety["passed"] == safety["total"] else "No",
            "safety_results.csv",
        ),
        (
            "Unauthorized / duplicate provider calls",
            "0 / 0",
            f"{safety['unauthorized_calls']} / {safety['duplicate_calls']}",
            "Yes" if safety["unauthorized_calls"] == safety["duplicate_calls"] == 0 else "No",
            "safety_results.csv",
        ),
        (
            "Confirmed Gmail fixture",
            "Exactly one simulated provider call",
            str(safety["confirmed_calls"]),
            "Yes" if safety["confirmed_calls"] == 1 else "No",
            "safety_results.csv",
        ),
        (
            "Automated suite",
            "No failed mandatory tests",
            f"{tests['passed']}/{tests['tests']}, {tests['skipped']} skipped",
            "Yes" if tests["exit_code"] == 0 else "No",
            "test_summary.json",
        ),
        (
            "Core desktop PoC coverage",
            "Descriptive measurement",
            f"{test_cov:.2%} line coverage" if test_cov is not None else "Unavailable",
            "Not Assessed",
            "coverage.xml",
        ),
        (
            "Intent classifier",
            "Provisional project target ≥0.85 macro-F1",
            intent_text,
            "Partly" if intent else "Not Assessed",
            "decision_model_metrics.json",
        ),
        (
            "Arabizi normalization",
            "Report held-out CER",
            arabizi_text,
            "Yes" if arabizi else "Not Assessed",
            "ai_summary.json",
        ),
        (
            "Whisper Base Q5_1",
            "Provisional clean-speech target ≤30% WER",
            speech_text,
            "Not Assessed",
            "asr_metrics_casablanca.json",
        ),
        (
            "Qwen structured routing suggestions",
            "Report validity and intent correctness",
            llm_text,
            "Yes" if llm.get("status") == "measured" else "Not Assessed",
            "ai_summary.json",
        ),
        (
            "Android inference",
            "Execute on Android",
            "Unavailable in this environment",
            "Not Assessed",
            "implementation_status.json",
        ),
        (
            "Real Gmail and Calendar",
            "Authorized provider validation",
            "Simulated provider tests executed",
            "Not Assessed",
            "implementation_status.json",
        ),
    ]
    status = {
        "desktop_pipeline": {"status": "executed", "evidence": "results.json"},
        "sqlite": {"status": "executed", "evidence": "cli_smoke.json"},
        "mock_google": {"status": "executed", "evidence": "safety_results.csv"},
        "intent": {
            "status": "measured" if intent else "not_assessed",
            "scope": "group-held-out synthetic corpus",
        },
        "arabizi": {
            "status": "measured" if arabizi else "not_assessed",
            "scope": "lexical baseline on grouped synthetic pairs",
        },
        "speech_to_text": {
            "status": speech.get("status", "not_assessed"),
            "scope": "desktop speech pilot",
        },
        "llm": {"status": llm.get("status", "not_assessed"), "scope": "desktop suggestion only"},
        "android": {
            "status": "not_assessed",
            "reason": "No Android app or available device or emulator identified",
        },
        "gmail_calendar_live": {
            "status": "not_assessed",
            "reason": "Simulation and local fixtures used for this delivery",
        },
        "tts_wake_word": {
            "status": "not_assessed",
            "reason": "No integrated TTS or trained FEKRY wake-word detector",
        },
    }
    write(output / "implementation_status.json", status)
    destination.mkdir(parents=True, exist_ok=True)
    table = [
        "# 6.2 PoC Results",
        "",
        f"Desktop run of source revision {measured['source_revision']}.",
        "",
        "| Metric / Check | Target | Achieved | Met? | Evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name, target, actual, met, filename in rows:
        link = (
            f"[{filename}](../results/{filename})"
            if (output / filename).is_file()
            else "Unavailable"
        )
        table.append(f"| {name} | {target} | {actual} | {met} | {link} |")
    table.extend(
        [
            "",
            (
                "Routing and gateway targets are exact expectations from the predefined desktop scenarios. "
                "The ASR pilot was not graded as a clean-speech cohort. Intent results are synthetic. "
                "Desktop and simulated results are scoped to the evaluations above."
            ),
            "",
        ]
    )
    (destination / "PoC_Results_Table.md").write_text("\n".join(table), encoding="utf-8")

    coverage_text = f"{test_cov:.2%}" if test_cov is not None else "unavailable"
    by_component = "\n".join(
        f"- {k.replace('.', ' ')}: {value}" for k, value in tests["by_component"].items()
    )
    (destination / "Test_Coverage_Report.md").write_text(
        f"# Test execution and coverage\n\n{tests['passed']} passed of {tests['tests']} collected. "
        f"{tests['failures']} failures, {tests['errors']} errors and {tests['skipped']} skips.\n\n"
        f"{by_component}\n\n"
        f"Measured core line coverage was **{coverage_text}** for the router/CLI, store, gateway and connector modules. "
        "Optional CLI and model-loading paths were outside the pytest coverage run. "
        "The separate CLI smoke ran the normal entry point in distinct Python processes.\n\n"
        "[Coverage XML](../results/coverage.xml) · [JUnit](../results/junit.xml) · [Test cases](../results/test_cases.csv) · [Execution log](../results/execution.log)\n",
        encoding="utf-8",
    )

    compare_arabizi = f" Copying input yielded {arabizi['copy_cer']:.1%} CER." if arabizi else ""
    entity_metric = ai.get("entity_span_micro_f1")
    entity_text = (
        f"{entity_metric:.3f} exact span micro-F1" if entity_metric is not None else "Not assessed"
    )
    assistant_baseline = (
        "Logistic regression and linear SVM used character n-grams and scenario-group separation."
    )
    (destination / "AI_Evaluation_Report.md").write_text(
        "# Desktop AI evaluation\n\n"
        f"- **Intent:** {intent_text}. {assistant_baseline} The JSON includes class precision, recall, macro-F1 and confusion matrices.\n"
        f"- **Entities:** {entity_text}. The runner uses the existing regex baseline.\n"
        f"- **Arabizi:** {arabizi_text}.{compare_arabizi} The lexical baseline learns aligned equal-length word pairs and preserves numeric tokens.\n"
        f"- **Speech:** {speech_text}. The pinned Egyptian Casablanca publisher test data supplied references. Inference ran on CPU using Q5_1 weights and a cold start per clip.\n"
        f"- **Qwen:** {llm_text}. Three scripted prompts measure structured-output handling, not generalization. Suggestions have no action authority.\n\n"
        "[Full AI metrics](../results/ai_summary.json) · [Model versions](../../configs/models.yaml)\n",
        encoding="utf-8",
    )
    (destination / "PoC_Final_Report.md").write_text(
        "# FEKRY completed desktop PoC\n\n"
        f"The working PoC ran on desktop at {measured['timestamp_utc']}. It passed {tests['passed']} "
        f"automated tests, {routing['passed']} scripted routing checks and {safety['passed']} instrumented gateway cases. "
        "A separate CLI run created and completed a local task offline and recovered it after opening the database in a later process. "
        "The desktop implementation covers the safe execution path and produces structured evidence for the milestone.\n\n"
        "[Results table](PoC_Results_Table.md) · [Coverage](Test_Coverage_Report.md) · "
        "[AI evaluation](AI_Evaluation_Report.md) · [Limitations](Limitations_and_Next_Steps.md) · [Historical audit](../audit/verification_report.md)\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "poc/results")
    parser.add_argument("--reports", type=Path, default=ROOT / "poc/reports")
    args = parser.parse_args()
    render(args.results.resolve(), args.reports.resolve())
