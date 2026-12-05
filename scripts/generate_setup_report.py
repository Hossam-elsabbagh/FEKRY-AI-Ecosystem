if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import html
import subprocess
from pathlib import Path

from scripts.common import RESULTS, ROOT, read, write

DOCS = ROOT / "docs/phase01"
LABELS = (
    "Windows inspection",
    "Repository organization",
    "Python environment",
    "AI architecture",
    "External datasets",
    "Custom datasets",
    "Pretrained models",
    "Shared AI contracts",
    "Experimentation",
    "Git and security",
    "Testing",
    "Report and dashboard",
    "Git review",
)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8").strip()


def mib(value):
    return f"{value / 1024**2:,.1f} MiB" if value is not None else "—"


def summarize(review):
    records = read(RESULTS / "setup_validation.json", {})
    hardware = read(RESULTS / "hardware_profile.json", {})
    environment = read(RESULTS / "environment_validation.json", {})
    datasets = read(ROOT / "data/manifests/dataset_registry.json", [])
    statistics = {
        row["id"]: row for row in read(ROOT / "data/manifests/dataset_statistics.json", [])
    }
    models = read(ROOT / "models/manifests/model_registry.json", [])
    runtime = {row["id"]: row for row in read(RESULTS / "model_validation.json", [])}
    custom = read(ROOT / "data/manifests/custom_dataset_registry.json", [])
    test = records.get("tests", {})
    disk = records.get("disk_usage", {})
    dataset_rows = [
        [
            row["id"],
            row["name"],
            row["download_status"],
            row["revision"],
            row["license"],
            mib(row["bytes"]),
            row.get("actual_record_count"),
            statistics.get(row["id"], {}).get("status"),
            row["validation_status"],
        ]
        for row in datasets
    ]
    model_rows = [
        [
            row["id"],
            row["name"],
            row["download_status"],
            row["revision"],
            row["license"],
            row["format"],
            mib(row["bytes"]),
            runtime.get(row["id"], {}).get("integrity"),
            runtime.get(row["id"], {}).get("load"),
            runtime.get(row["id"], {}).get("inference"),
        ]
        for row in sorted(models, key=lambda row: row["id"])
    ]
    summary = {
        "status": records.get("status", "IN PROGRESS"),
        "branch": git("branch", "--show-current"),
        "remote": git("remote", "get-url", "origin"),
        "hardware": hardware,
        "environment": environment,
        "datasets": dataset_rows,
        "models": model_rows,
        "statistics": statistics,
        "runtime": runtime,
        "custom": custom,
        "test": test,
        "disk": disk,
        "blockers": records.get("blockers", []),
        "contract": records.get("contracts", {}),
        "git_review": review,
    }
    statuses = [
        "COMPLETED" if hardware else "IN PROGRESS",
        "COMPLETED",
        "COMPLETED" if environment.get("status") == "PASSED" else "PARTIALLY COMPLETED",
        "COMPLETED",
        "PARTIALLY COMPLETED"
        if any(
            row.get("priority") != "optional" and row["download_status"] != "DOWNLOADED"
            for row in datasets
        )
        else "COMPLETED"
        if datasets
        else "IN PROGRESS",
        "COMPLETED" if records.get("custom_dataset_validation") == "PASSED" else "IN PROGRESS",
        "COMPLETED"
        if records.get("models_downloaded") == records.get("essential_models_registered")
        and all(
            runtime.get(row["id"], {}).get("inference") == "PASSED"
            for row in models
            if row["priority"] != "optional"
        )
        else "PARTIALLY COMPLETED",
        "COMPLETED" if records.get("contracts", {}).get("status") == "PASSED" else "IN PROGRESS",
        "COMPLETED",
        "COMPLETED",
        "COMPLETED" if test.get("status") == "PASSED" else "PARTIALLY COMPLETED",
        "COMPLETED",
        "COMPLETED" if review.get("status") == "PASSED" else "IN PROGRESS",
    ]
    summary["stages"] = [
        [f"{idx:02d}", label, status]
        for idx, (label, status) in enumerate(zip(LABELS, statuses), 1)
    ]
    return summary


DATA_HEADER = [
    "ID",
    "Dataset",
    "Acquisition",
    "Revision",
    "License",
    "Size",
    "Valid records",
    "Inspection",
    "Validation",
]
MODEL_HEADER = [
    "ID",
    "Model",
    "Acquisition",
    "Revision",
    "License",
    "Format",
    "Size",
    "Integrity",
    "Load",
    "Inference",
]
STAGE_HEADER = ["Stage", "Deliverable", "Status"]
LINKS = [
    ("Final setup report", "FINAL_SETUP_REPORT.md"),
    ("Progress", "PROGRESS.md"),
    ("External dataset access", "04_external_datasets.md"),
    ("Custom schemas", "05_custom_datasets.md"),
    ("Routing architecture", "../architecture/intelligent_model_routing.md"),
    ("Tests and verification", "10_testing_and_verification.md"),
    ("Dataset statistics", "../../data/manifests/dataset_statistics.json"),
    ("Model validation", "../../experiments/results/model_validation.json"),
]


def md_table(headers, rows):
    def line(row):
        return (
            "| "
            + " | ".join(
                str(value if value is not None else "—").replace("|", "\\|") for value in row
            )
            + " |"
        )

    return "\n".join([line(headers), line(["---"] * len(headers)), *(line(row) for row in rows)])


def write_markdown(summary):
    stages = md_table(STAGE_HEADER, summary["stages"])
    (DOCS / "PROGRESS.md").write_text(
        f"# FEKRY Phase 01\n\n**{summary['status']}**\n\n{stages}\n\n"
        "OUT OF SCOPE — production collection and training, Android code, and service integrations.\n",
        encoding="utf-8",
    )
    test = summary["test"]
    hw = summary["hardware"]
    env = summary["environment"]
    disk = summary["disk"]
    repo = summary["git_review"]
    custom = md_table(
        ["Collection", "Future target", "Synthetic examples"],
        [
            [f"[{row['id']}](../../{row['schema']})", row["target"], row["illustrative_samples"]]
            for row in summary["custom"]
        ],
    )
    stats = md_table(
        ["Dataset", "Files", "Valid", "Flagged / invalid"],
        [
            [key, row["files"], row["valid_records"], row["invalid_records"]]
            for key, row in summary["statistics"].items()
        ],
    )
    runtime = md_table(
        ["Model", "Offline load", "Inference", "Elapsed ms", "Peak working set", "Detail"],
        [
            [
                key,
                row.get("load"),
                row.get("inference"),
                row.get("inference_ms"),
                mib(row.get("process_peak_working_set_bytes")),
                row.get("detail"),
            ]
            for key, row in sorted(summary["runtime"].items())
        ],
    )
    blockers = (
        "\n".join(f"- **{row['item']}** · {row['detail']}" for row in summary["blockers"])
        or "None recorded."
    )
    packages = md_table(["Package", "Installed version"], sorted(env.get("versions", {}).items()))
    paths = md_table(
        ["Directory", "Logical contents"],
        [[path, mib(size)] for path, size in disk.get("directories", {}).items()],
    )
    git_files = "\n".join(f"- `{path}`" for path in repo.get("changes", []))
    data = md_table(DATA_HEADER, summary["datasets"])
    models = md_table(MODEL_HEADER, summary["models"])
    text = f"""# FEKRY Phase 01 setup report

**{summary["status"]}** · [Dashboard](dashboard.html) · [Progress](PROGRESS.md)

FEKRY is an Android personal-assistant research project for Egyptian Arabic, English, code-switching and typed Arabizi. Phase 01 prepares local-first AI components and development assets.

- Workspace · `{ROOT}`
- Remote · {summary["remote"]}
- Active branch · `{summary["branch"]}`
- Starting commit · `{git("rev-parse", "origin/main")}`

## Hardware and Python

{hw.get("windows")} {hw.get("architecture")} build {hw.get("version")}. CPU {hw.get("cpu", [{}])[0].get("Name")}. GPU {hw.get("gpu", [{}])[0].get("Name")}. Installed RAM was {mib(hw.get("ram_bytes"))} and initial available RAM was {mib(hw.get("available_ram_bytes"))}. The WMI adapter figure for this integrated GPU does not establish dedicated VRAM.

Python {env.get("python", "pending")} · environment {env.get("status", "NOT RUN")} · CPU tensor test {env.get("torch_cpu")} · CUDA available {env.get("cuda_available")} · ONNX providers {env.get("onnx_providers")}. Pip check: {env.get("pip_check", "NOT RUN")}.

<details>
<summary>Installed package versions</summary>

{packages}

[Full reproducible Windows CPU dependency manifest](../../experiments/results/requirements-windows-cpu.lock.txt)

</details>

## Architecture and contracts

[Architecture](../architecture/local_first_ai_architecture.md) · [Routing](../architecture/intelligent_model_routing.md) · [Contracts](07_ai_contracts.md).

The Python prototype routes by modality, capabilities and memory, checks candidate output, and bounds escalation. Action validation uses trusted host permissions and approval for the current revision and parameters. Shared contracts status is {summary["contract"].get("status", "NOT RUN")}. The proposal’s hosted backend architecture is superseded for internal inference by the Android local-first target. Provider calls and Android runtime integration remain future work.

## External datasets

{data}

{stats}

ArzEn-MultiGenre counts are observed rows across all published workbooks, including alternative subtitle alignments. Missing pairs are flagged. MASSIVE counts cover the two extracted locales and preserve publisher partitions. See [access instructions](04_external_datasets.md), [dataset registry](../../data/manifests/dataset_registry.json) and [dataset statistics](../../data/manifests/dataset_statistics.json).

## Custom datasets

{custom}

The ten schemas support future collection. Synthetic examples are illustrative and pending human review. Speech, wake word and OCR sample files await authorized media. [Split rules](../annotation_guidelines/splitting.md).

## Pretrained models

{models}

{runtime}

Model integrity records and smoke checks are available in the [registry](../../models/manifests/model_registry.json) and [validation JSON](../../experiments/results/model_validation.json). Elapsed times are Windows smoke measurements. Native subprocess timings include model loading. Production scores, mobile latency and comparative memory are unknown.

## Tests, experiments and disk

Automated tests: {test.get("passed", 0)} passed, {test.get("failure", 0)} failed, {test.get("error", 0)} errors, {test.get("skipped", 0)} skipped. [Test results](../../experiments/results/test_results.json). The eight [research experiment definitions](08_experimentation_setup.md) are configured with NOT RUN results.

The workspace contained {mib(disk.get("workspace_bytes"))} of logical file contents with {mib(disk.get("drive_free_bytes"))} free on D: at verification.

{paths}

## Setup issues resolved

The public bulk ZIP for ArzEn-MultiGenre returned HTTP 403. The individual publisher downloads were available and verified. Early overlapping acquisition attempts caused a Windows sharing error and incomplete registry metadata. Sequential retries recovered the completed downloads. The acquisition code now takes a per-registry lock, writes normalized pending entries, and retries transient Windows rename failures. A dataset validator wrote its result over the extracted MASSIVE license. The original license was restored byte-for-byte from the verified archive, the write path was corrected, and a repeated-validation regression test now checks that extraction remains unchanged. Fixture failures in entity offsets and the mocked HTTP context manager were also corrected and rerun.

## Remaining dependencies and limitations

{blockers}

Additional future work includes paired corpus review, contributor collection, research experiments, model training, on-device benchmarking, Android integration, and Calendar and Gmail execution.

## Git review

Review status {repo.get("status", "IN PROGRESS")}. {repo.get("detail", "")}

<details>
<summary>Files prepared for review</summary>

{git_files}

</details>

Suggested commit message: `feat(ai): initialize FEKRY Phase 01 AI infrastructure`

## Reproduce

See the [PowerShell commands in the README](../../README.md#phase-01-ai-infrastructure).
Run the environment setup, dataset download and inspection, model acquisition and validation, then setup verification. Regenerate this page using `python scripts/generate_setup_report.py` from the project environment.
"""
    (DOCS / "FINAL_SETUP_REPORT.md").write_text(text, encoding="utf-8")
    (DOCS / "10_testing_and_verification.md").write_text(
        "# Testing and verification\n\n" + f"Automated status {test.get('status', 'NOT RUN')}. "
        f"{test.get('passed', 0)} passed, {test.get('failure', 0)} failed, "
        f"{test.get('error', 0)} errors and {test.get('skipped', 0)} skipped.\n\n"
        "[Tests](../../experiments/results/test_results.json) · [Setup verification]"
        "(../../experiments/results/setup_validation.json).\n",
        encoding="utf-8",
    )
    (DOCS / "02_python_environment.md").write_text(
        "# Python environment\n\n" + f"Python {env.get('python', 'pending')} in .venv. "
        f"Environment {env.get('status', 'NOT RUN')}. CPU tensor smoke {env.get('torch_cpu')}. "
        f"CUDA {env.get('cuda_available')}. ONNX providers {env.get('onnx_providers')}. "
        f"Pip check: {env.get('pip_check', 'NOT RUN')}.\n\n"
        "[Validation](../../experiments/results/environment_validation.json) · [Dependency lock]"
        "(../../experiments/results/requirements-windows-cpu.lock.txt).\n",
        encoding="utf-8",
    )


def esc(value):
    return html.escape(str(value if value is not None else "—"))


def table(headers, rows):
    cells = "".join(f'<th scope="col">{esc(item)}</th>' for item in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{esc(value)}</td>" for value in row) + "</tr>" for row in rows
    )
    return f'<div class="table"><table><thead><tr>{cells}</tr></thead><tbody>{body}</tbody></table></div>'


def write_dashboard(summary):
    style = (ROOT / "scripts/report_style.css").read_text(encoding="utf-8")
    hw, disk, test = (summary[key] for key in ("hardware", "disk", "test"))
    sections = [
        ("stages", "Phase progress", table(STAGE_HEADER, summary["stages"])),
        (
            "datasets",
            "Datasets",
            table(DATA_HEADER, summary["datasets"])
            + "".join(
                f"<details><summary>{esc(key)} statistics</summary>"
                + table(
                    ["File", "Valid", "Flagged / invalid", "Splits"],
                    [
                        [
                            path,
                            row.get("valid_records"),
                            row.get("invalid_records"),
                            row.get("splits") or "—",
                        ]
                        for path, row in item.get("per_file", {}).items()
                    ],
                )
                + f"<p>{esc(item.get('record_count_note', item['status']))}</p></details>"
                for key, item in summary["statistics"].items()
                if item.get("per_file")
            ),
        ),
        (
            "custom",
            "Custom data targets",
            table(
                ["Collection", "Future target", "Synthetic examples"],
                [
                    [row["id"], row["target"], row["illustrative_samples"]]
                    for row in summary["custom"]
                ],
            ),
        ),
        (
            "models",
            "Models",
            table(MODEL_HEADER, summary["models"])
            + "".join(
                f"<details><summary>{esc(key)} validation detail</summary><p>{esc(row.get('detail') or row['inference'])}</p></details>"
                for key, row in sorted(summary["runtime"].items())
            ),
        ),
        (
            "routing",
            "Routing architecture",
            "<ol class='sequence' aria-label='Inference stages'>"
            + "".join(
                f"<li>{esc(x)}</li>"
                for x in [
                    "Input",
                    "Preprocessing",
                    "Decision router",
                    "Eligible models",
                    "Evaluate result",
                    "Validate plan",
                    "User confirmation",
                ]
            )
            + "</ol><p>Result evaluation can accept an interpretation, ask for clarification, escalate within a fixed budget or reject an unsupported request.</p>",
        ),
        (
            "system",
            "Hardware and repository",
            table(
                ["Item", "Observed value"],
                [
                    [
                        "System",
                        f"{hw.get('windows')} {hw.get('architecture')} ({hw.get('version')})",
                    ],
                    ["CPU", hw.get("cpu", [{}])[0].get("Name")],
                    ["GPU", hw.get("gpu", [{}])[0].get("Name")],
                    ["Installed RAM", mib(hw.get("ram_bytes"))],
                    ["Initial available RAM", mib(hw.get("available_ram_bytes"))],
                    ["Python", summary["environment"].get("python")],
                    ["Branch", summary["branch"]],
                    ["Remote", summary["remote"]],
                    ["Workspace disk", mib(disk.get("workspace_bytes"))],
                    ["Drive free", mib(disk.get("drive_free_bytes"))],
                ],
            )
            + "<details><summary>Repository structure and disk use</summary>"
            + table(
                ["Directory", "Logical contents"],
                [[name, mib(size)] for name, size in disk.get("directories", {}).items()],
            )
            + "</details>",
        ),
        (
            "blockers",
            "Remaining dependencies",
            table(["Item", "Detail"], [[row["item"], row["detail"]] for row in summary["blockers"]])
            if summary["blockers"]
            else "<p>None recorded.</p>",
        ),
    ]
    nav = "".join(f'<a href="#{key}">{esc(title)}</a>' for key, title, _ in sections)
    body = "".join(
        f'<section id="{key}"><h2>{esc(title)}</h2>{content}</section>'
        for key, title, content in sections
    )
    metrics = [
        (
            sum(row[2] == "DOWNLOADED" for row in summary["datasets"]),
            "Publisher datasets downloaded",
        ),
        (
            sum(row[2] == "DOWNLOADED" for row in summary["models"]),
            "Model registry entries downloaded",
        ),
        (f"{test.get('passed', 0)} / {test.get('total', 0)}", "Automated tests passed"),
        (mib(disk.get("workspace_bytes")), "Workspace size"),
    ]
    cards = "".join(
        f'<div class="metric"><strong>{esc(value)}</strong><small>{esc(label)}</small></div>'
        for value, label in metrics
    )
    links = " · ".join(f'<a href="{href}">{esc(label)}</a>' for label, href in LINKS)
    status = summary["status"]
    markup = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>FEKRY Phase 01 Setup</title><style>{style}</style></head>
<body><header><span class="status {"good" if status == "COMPLETED" else ""}">{esc(status)}</span>
<h1>FEKRY Phase 01</h1><p>Local-first AI infrastructure setup</p>
<nav aria-label="Report sections">{nav}</nav></header>
<main><div class="grid" aria-label="Verification totals">{cards}</div>{body}</main>
<footer><nav aria-label="Local documentation">{links}</nav></footer></body></html>"""
    (DOCS / "dashboard.html").write_text(markup, encoding="utf-8")


def generate():
    review = read(RESULTS / "git_review.json", {})
    summary = summarize(review)
    write_markdown(summary)
    write_dashboard(summary)
    write(RESULTS / "stage_progress.json", summary["stages"])
    print(f"Generated Phase 01 report and offline dashboard ({summary['status']})")


if __name__ == "__main__":
    generate()
