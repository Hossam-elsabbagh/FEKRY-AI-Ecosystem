if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

from scripts.common import CACHE, RESULTS, ROOT, config, read, write
from scripts.validate_contracts import validate


def total_bytes(folder):
    return sum(path.stat().st_size for path in folder.rglob("*") if path.is_file())


def tests():
    temp = CACHE / "verification"
    temp.mkdir(parents=True, exist_ok=True)
    xml = temp / "pytest.xml"
    xml.unlink(missing_ok=True)
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-v",
            "--junitxml",
            str(xml),
            "--basetemp",
            str(temp / "pytest"),
        ],
        cwd=ROOT,
        check=False,
    )
    cases = []
    if xml.exists():
        for case in ElementTree.parse(xml).iter("testcase"):
            outcome = next(
                (name for name in ("failure", "error", "skipped") if case.find(name) is not None),
                "passed",
            )
            cases.append(
                {
                    "test": f"{case.get('classname')}.{case.get('name')}",
                    "status": outcome,
                    "seconds": float(case.get("time", "0")),
                }
            )
    report = {
        "status": "PASSED" if completed.returncode == 0 and cases else "FAILED",
        "exit_code": completed.returncode,
        "total": len(cases),
        **{
            status: sum(case["status"] == status for case in cases)
            for status in ("passed", "failure", "error", "skipped")
        },
        "cases": cases,
    }
    write(RESULTS / "test_results.json", report)
    return report


def verify(run_tests=True):
    environment = read(RESULTS / "environment_validation.json", {})
    datasets = read(ROOT / "data/manifests/dataset_registry.json", [])
    statistics = read(ROOT / "data/manifests/dataset_statistics.json", [])
    models = read(ROOT / "models/manifests/model_registry.json", [])
    smoke = read(RESULTS / "model_validation.json", [])
    contract = validate()
    test = tests() if run_tests else read(RESULTS / "test_results.json", {})
    custom = read(ROOT / "data/manifests/custom_dataset_registry.json", [])
    blockers = []
    for row in datasets + models:
        if row.get("download_status") in {"BLOCKED", "FAILED", "PARTIALLY DOWNLOADED"}:
            blockers.append(
                {
                    "item": row["id"],
                    "priority": row["priority"],
                    "detail": row.get("detail") or row["access"],
                }
            )
    for row in smoke:
        if row.get("detail"):
            blockers.append(
                {"item": f"{row['id']} runtime", "priority": "validation", "detail": row["detail"]}
            )
    for name, detail in environment.get("missing_or_broken", {}).items():
        blockers.append({"item": name, "priority": "environment", "detail": detail})
    expected_models = {
        row["id"] for row in config("models")["models"] if row["priority"] != "optional"
    }
    expected_datasets = {
        row["id"] for row in config("datasets")["datasets"] if row["priority"] != "optional"
    }
    verified_models = {row["id"] for row in smoke if row["integrity"] == "PASSED"}
    inspected_datasets = {row["id"] for row in statistics if row["status"].startswith("INSPECTED")}
    known = {row["item"] for row in blockers}
    for identifier in sorted(
        expected_models - verified_models | expected_datasets - inspected_datasets
    ):
        if identifier not in known:
            blockers.append(
                {
                    "item": identifier,
                    "priority": "essential",
                    "detail": "Required local validation is pending",
                }
            )
    files = [
        "ml",
        "data",
        "models",
        "contracts",
        "configs",
        "scripts",
        "experiments",
        "docs",
        "tests",
        ".venv",
        ".cache",
        ".git",
        ".github",
        ".vscode",
    ]
    project_bytes = total_bytes(ROOT)
    report = {
        "status": "PARTIALLY COMPLETED"
        if blockers or environment.get("status") != "PASSED" or test.get("status") != "PASSED"
        else "COMPLETED",
        "environment": environment.get("status", "NOT RUN"),
        "dataset_download_ready": (ROOT / "scripts/download_datasets.py").is_file(),
        "dataset_inspection_status": {row["id"]: row["status"] for row in statistics},
        "datasets_downloaded": sum(row.get("download_status") == "DOWNLOADED" for row in datasets),
        "models_downloaded": sum(row.get("download_status") == "DOWNLOADED" for row in models),
        "essential_models_registered": len(expected_models),
        "model_validation_status": {row["id"]: row.get("inference") for row in smoke},
        "custom_datasets_defined": len(custom),
        "custom_dataset_validation": "PASSED" if not contract["custom"]["errors"] else "FAILED",
        "routing": "VERIFIED" if test.get("status") == "PASSED" else "CHECK TESTS",
        "contracts": contract,
        "tests": {k: v for k, v in test.items() if k != "cases"},
        "disk_usage": {
            "workspace_bytes": project_bytes,
            "drive_free_bytes": shutil.disk_usage(ROOT).free,
            "directories": {
                name: total_bytes(ROOT / name) for name in files if (ROOT / name).exists()
            },
        },
        "blockers": blockers,
    }
    write(RESULTS / "setup_validation.json", report)
    print(
        f"Setup: {report['status']} | datasets: {report['datasets_downloaded']} | "
        f"models: {report['models_downloaded']} | tests: {test.get('status', 'NOT RUN')}"
    )
    return report


if __name__ == "__main__":
    raise SystemExit(verify()["tests"].get("status") != "PASSED")
