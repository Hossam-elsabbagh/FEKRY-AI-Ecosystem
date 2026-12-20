"""Render concise project reports from source checks and measured artifacts."""

import csv
from collections import Counter

from scripts.common import ROOT, read, write
from scripts.mission_download import RAW
from scripts.mission_sources import REPORTS


def size(directory):
    return sum(file.stat().st_size for file in directory.rglob("*") if file.is_file())


def md(name, title, lines):
    path = REPORTS / f"{name}.md"
    path.write_text(f"# {title}\n\n" + "\n".join(lines) + "\n", encoding="utf-8")


def generate():
    REPORTS.mkdir(parents=True, exist_ok=True)
    metadata = read(REPORTS / "source_metadata.json", [])
    if not metadata:
        raise ValueError("Run metadata-only before generating the mission reports")
    pilot = read(REPORTS / "download_pilot.json", {})
    standard = read(REPORTS / "download_standard.json", {})
    manifests = {
        **read(REPORTS / "preprocessing_metrics.json", {}),
        **read(REPORTS / "evaluation_manifest_metrics.json", {}),
    }
    decision = read(REPORTS / "decision_model_metrics.json", {})
    asr_runs = [
        item
        for dataset in ("casablanca", "gigaspeechbench")
        if (item := read(REPORTS / f"asr_metrics_{dataset}.json", {}))
    ]
    asr = asr_runs[0] if asr_runs else {}
    routing = read(REPORTS / "routing_comparison.json", {})
    export = read(REPORTS / "onnx_parity.json", {})
    audit = read(REPORTS / "dataset_leakage_audit.json", {})
    machine = read(REPORTS / "environment_report.json", {})
    statuses = {}
    access, licenses, storage, stats = [], [], [], []
    inventory = []
    for source in metadata:
        key = source["key"]
        transfer = standard.get(key, pilot.get(key, {}))
        status = transfer.get("status", source["status"])
        local_bytes = size(RAW / key)
        statuses[key] = {
            "status": status,
            "local_raw_bytes": local_bytes,
            "revision": source.get("revision"),
            "allowed_use": source["allowed_use"],
            "transfer": transfer.get("status"),
            "detail": source["detail"]
            if source["access"] != "approved"
            else transfer.get("detail", source["detail"]),
        }
        access.append(
            f"- **{source['name']}** · `{status}`. {statuses[key]['detail']} [Publisher]({source['source']})"
        )
        statement = (
            source.get("license_review")
            or source.get("publisher_license")
            or "Terms require verification"
        )
        licenses.append(
            f"- **{source['name']}** · {statement}. Project usage `{source['allowed_use']}`. {source['notes']} [Publisher]({source['source']})"
        )
        storage.append(f"| {key} | {local_bytes:,} | {status} |")
        inventory.append({**source, **statuses[key]})
    with (REPORTS / "dataset_inventory.csv").open("w", encoding="utf-8", newline="") as stream:
        fields = [
            "key",
            "name",
            "status",
            "revision",
            "publisher_license",
            "allowed_use",
            "local_raw_bytes",
            "file_count",
            "known_bytes",
            "detail",
            "source",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(inventory)
    raw_bytes = size(RAW)
    processed_bytes = size(ROOT / "data/processed/mission")
    status_counts = Counter(item["status"] for item in statuses.values())
    summary = {
        "datasets": statuses,
        "status_counts": dict(status_counts),
        "mission_raw_bytes": raw_bytes,
        "mission_processed_bytes": processed_bytes,
        "measured_manifests": manifests,
    }
    write(REPORTS / "download_summary.json", summary)
    md(
        "dataset_access_report",
        "Dataset access",
        access
        + [
            "",
            "A public source confirming Zewail City access to BOLT LDC2025S09 was not found. The previous LDC2017T07 request covers a separate SMS/chat release. [LDC catalog](https://catalog.ldc.upenn.edu/LDC2025S09)",
        ],
    )
    md("dataset_licenses", "Dataset licenses and permitted use", licenses)
    md(
        "dataset_storage_report",
        "Dataset storage",
        [
            f"Mission raw files use {raw_bytes:,} bytes. Derived files and manifests use {processed_bytes:,} bytes.",
            "",
            "| Dataset | Raw bytes on disk | Status |",
            "| --- | ---: | --- |",
            *storage,
        ],
    )
    gpu = ", ".join(adapter["Name"] for adapter in machine.get("gpu", [])) or "Unverified"
    md(
        "hardware_report",
        "Hardware and software",
        [
            f"Desktop host `{machine.get('os', 'unverified')}` with {machine.get('cpu', 'unverified')} and {gpu}.",
            f"Installed RAM: {machine.get('ram_bytes', 0) / 2**30:.2f} GiB. Free project-drive storage at inspection: {machine.get('disk_free_bytes', 0) / 2**30:.2f} GiB.",
            f"CUDA availability: `{machine.get('cuda_available')}`. FFmpeg on PATH: `{machine.get('ffmpeg_on_path')}`. The inspected compute plan uses CPU and bounded audio reads.",
            "",
            "See [environment_report.json](environment_report.json) for exact packages and detected model artifacts.",
        ],
    )
    for key, item in manifests.items():
        stats.append(
            f"| {key} | {sum(item['counts'].values()):,} | {item['audio_hours']:.4f} | {', '.join(f'{state} {count:,}' for state, count in item['counts'].items())} |"
        )
    md(
        "dataset_statistics",
        "Measured dataset statistics",
        [
            "| Manifest | Rows | Hours | Quality counts |",
            "| --- | ---: | ---: | --- |",
            *stats,
            "",
            "`asr_train` and `asr_evaluation` are task views. Count their hours only once. Published source estimates are separate from measured local hours.",
        ],
    )
    md(
        "preprocessing_report",
        "Audio and text preprocessing",
        [
            "Training audio is converted to 16 kHz mono PCM16. Source WAVs and evaluation containers are retained unchanged.",
            "The manifest records decode errors, out-of-range duration, clipping, insufficient energy, and mismatch between audio and metadata durations. Activity is an energy heuristic. The lower energy percentile is a noise proxy.",
            "Policies preserve the original transcript alongside the normalized form. Semantic alignment and acoustic noise grading require sampled human review.",
            "",
            "See [measured counts](dataset_statistics.md) and [configuration](../configs/training.yaml).",
        ],
    )
    collision_count = len(audit.get("train_eval_collisions", []))
    near_count = len(audit.get("near_duplicate_candidates", []))
    waveform = audit.get("cross_partition_waveform_review", {})
    md(
        "dataset_leakage_audit",
        "Dataset leakage audit",
        [
            f"Exact train/evaluation collisions found: **{collision_count if audit else 'unmeasured'}**.",
            f"Candidate groups sharing a coarse acoustic fingerprint and duration bin: **{near_count if audit else 'unmeasured'}**.",
            f"Known source sessions crossing partitions: **{len(audit.get('known_sessions_crossing_splits', [])) if audit else 'unmeasured'}**.",
            f"The waveform check compared {waveform.get('candidate_pairs', 0)} cross-partition candidate pairs and found {waveform.get('strong_matches', 0)} strong matches, with {waveform.get('read_errors', 0)} decode errors.",
            "",
            "Exact comparison uses canonical 16 kHz PCM. Coarse fingerprints flag candidates for review. Missing speaker or source identities limit the audit, and no universal speaker-disjoint claim applies.",
            "",
            "See [audit coverage](dataset_leakage_audit.json) and [split methodology](../docs/EVALUATION_METHODOLOGY.md).",
        ],
    )
    scores = ["| Model | Accuracy | Macro-F1 | Batch ms/row |", "| --- | ---: | ---: | ---: |"]
    for name, item in decision.get("models", {}).items():
        scores.append(
            f"| {name} | {item['accuracy']:.4f} | {item['macro_f1']:.4f} | {item['batched_prediction_ms_per_row']:.4f} |"
        )
    md(
        "decision_model_evaluation",
        "Decision model evaluation",
        [
            *scores,
            "",
            f"Group split: `{decision.get('split_groups', {})}`. Exact regex entity span micro-F1: `{decision.get('entity_exact_span_micro_f1', 'unmeasured')}`.",
            "Synthetic templates and candidate labels are pending review. The classifier result does not establish real-user accuracy.",
            "",
            "| Routing path | Intent accuracy | Decision accuracy | Median ms | LLM calls |",
            "| --- | ---: | ---: | ---: | ---: |",
            *(
                f"| {name} | {item['intent_accuracy']:.3f} | {item['decision_accuracy']:.3f} | {item['median_ms']:.2f} | {item['llm_invocation_rate']:.0%} |"
                for name, item in routing.get("models", {}).items()
            ),
            routing.get("scope", "The routing comparison is pending."),
            "",
            "Detailed confusion matrices, language-form scores, confidence coverage, and test counts are in [decision_model_metrics.json](decision_model_metrics.json).",
        ],
    )
    asr_lines = []
    for result in asr_runs:
        asr_lines.extend(
            [
                f"## {result['dataset']}",
                "",
                result["backend"],
                "",
                "| Model | Clips | WER | CER | P95 seconds | RTF |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for name, item in result["models"].items():
            all_rows = item["metrics"]["all"]
            asr_lines.append(
                f"| {name} | {all_rows['clips']} | {all_rows['wer']:.3f} | {all_rows['cer']:.3f} | {item['p95_seconds']:.3f} | {item['realtime_factor']:.3f} |"
            )
        asr_lines.extend(["", result["selection"], ""])
    md(
        "asr_evaluation",
        "ASR zero-shot evaluation",
        [
            *(asr_lines or ["A measured evaluation is pending."]),
            "Results are desktop pilot measurements from a bounded sample. A larger, independently reviewed language and noise evaluation remains necessary.",
        ],
    )
    md(
        "wake_word_evaluation",
        "Wake-word evaluation",
        [
            "Training and evaluation are pending verified, consented Egyptian wake-word and continuous-negative recordings.",
            "Measure detection recall and false rejection on speaker-held-out positives. Measure false activations per hour on continuous negatives and latency relative to the end of the phrase.",
            "",
            "Targets: at least 90% recall and at most one false activation per hour. See [collection guide](../docs/DATA_COLLECTION_GUIDE.md).",
        ],
    )
    md(
        "tts_evaluation",
        "Egyptian Arabic TTS evaluation",
        [
            "Voice evaluation is pending source rights and an approved Egyptian voice. Use human ratings for naturalness, pronunciation, and intelligibility. Measure file size and CPU real-time factor separately.",
            "Keep synthetic and consented human audio inventories separate.",
        ],
    )
    md(
        "mobile_optimization",
        "Local mobile optimization",
        [
            f"ONNX head parity: `{export.get('identical_top_label', 'unmeasured')}` across `{export.get('examples', 0)}` rows. FP32 head bytes: `{export.get('model_bytes', 0)}`.",
            f"INT8 comparison: `{export.get('int8', {})}`.",
            "",
            "See [deployment guide](../docs/MODEL_DEPLOYMENT_GUIDE.md) for preprocessing parity and Android measurement requirements.",
        ],
    )
    md(
        "model_comparison",
        "Model comparison",
        [
            "| Component | Exercised | Next comparison |",
            "| --- | --- | --- |",
            "| Intent | Character n-gram TF-IDF with Logistic Regression and SVM | Independently authored mixed-language commands, calibrated neural alternative |",
            f"| ASR | {', '.join(asr.get('models', {})) or 'Evaluation pending'} | Held-out Egyptian and code-switched slices, alternate checkpoints |",
            "| Wake word | Collection infrastructure | DS-CNN and compact keyword spotting on consented data |",
            "| TTS | Rights and evaluation criteria | Licensed Egyptian Piper or VITS voices |",
            f"| Routing | Synthetic comparison measured on {routing.get('rows', 0)} cases | Independent workflow and confirmation benchmark |",
        ],
    )
    md(
        "final_phase_report",
        "FEKRY dataset engineering phase report",
        [
            f"Source verification covers **{len(metadata)}** dataset entries. Mission source and derived files occupy **{(raw_bytes + processed_bytes) / 10**9:.3f} GB**.",
            f"The Egyptian GigaSpeech pilot retained **{manifests.get('asr_train', {}).get('audio_hours', 0):.3f} hours** of audio with weak labels. See the [inventory](dataset_inventory.csv) for transfer and access status.",
            f"Prepared **{manifests.get('asr_evaluation', {}).get('audio_hours', 0):.3f} hours** of separate Egyptian evaluation audio.",
            "",
            "- [Measured dataset statistics](dataset_statistics.md)",
            "- [License decisions](dataset_licenses.md)",
            "- [Audio and text preprocessing](preprocessing_report.md)",
            "- [Decision model metrics](decision_model_evaluation.md)",
            "- [ASR pilot](asr_evaluation.md)",
            "- [Leakage and audit coverage](dataset_leakage_audit.md)",
            "- [Desktop export and mobile status](mobile_optimization.md)",
            "- [Persistent execution checklist](../STATUS.md)",
            "",
            "Remaining acceptance work includes manual releases and provenance decisions, native-speaker collection, independent intent labels, staged speech training, full architecture comparisons, and physical Android benchmarking.",
        ],
    )
    return {
        "report": "reports/final_phase_report.md",
        "raw_bytes": raw_bytes,
        "processed_bytes": processed_bytes,
        "status_counts": dict(status_counts),
    }
