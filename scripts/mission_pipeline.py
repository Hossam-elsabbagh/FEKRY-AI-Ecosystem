"""Run reproducible FEKRY dataset and baseline stages independently."""

import argparse
import json
import platform
import shutil
import subprocess
import sys
from importlib import metadata, util
from pathlib import Path

import psutil

from scripts.common import CACHE, ROOT, config, read, write
from scripts.mission_sources import REPORTS


def environment():
    video = []
    cpu = platform.processor()
    pwsh = shutil.which("powershell") or shutil.which("pwsh")
    if pwsh and sys.platform == "win32":
        command = (
            "@{cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name); "
            "gpu=@(Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM)} | ConvertTo-Json -Compress"
        )
        output = subprocess.run(
            [pwsh, "-NoProfile", "-Command", command],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        host = json.loads(output.stdout)
        cpu, video = host["cpu"], host["gpu"]
    cuda = None
    if util.find_spec("torch"):
        import torch

        cuda = torch.cuda.is_available()
    packages = {}
    for name in (
        "numpy",
        "scipy",
        "soundfile",
        "torch",
        "transformers",
        "onnx",
        "onnxruntime",
        "scikit-learn",
        "pyarrow",
    ):
        try:
            packages[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            packages[name] = None
    result = {
        "os": platform.system(),
        "os_version": platform.version(),
        "cpu": cpu,
        "logical_cores": psutil.cpu_count(),
        "ram_bytes": psutil.virtual_memory().total,
        "available_ram_bytes": psutil.virtual_memory().available,
        "gpu": video,
        "cuda_available": cuda,
        "python": platform.python_version(),
        "virtual_environment": sys.prefix != sys.base_prefix,
        "workspace_venvs": [
            name
            for name in (".venv", ".cache/mission-venv")
            if (ROOT / name / "pyvenv.cfg").is_file()
        ],
        "git": subprocess.check_output(["git", "--version"], text=True).strip(),
        "ffmpeg_on_path": bool(shutil.which("ffmpeg")),
        "disk_free_bytes": shutil.disk_usage(ROOT).free,
        "packages": packages,
        "cached_model_keys": [
            entry["key"]
            for entry in config("models")["models"]
            if any(
                path.is_file()
                and path.suffix in {".bin", ".onnx", ".gguf", ".safetensors", ".traineddata"}
                for path in (ROOT / entry["local_path"]).rglob("*")
            )
        ],
    }
    write(REPORTS / "environment_report.json", result)
    return result


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--profile", choices=("metadata-only", "pilot", "standard", "full"), default="metadata-only"
    )
    parser.add_argument(
        "--stage",
        choices=(
            "environment",
            "sources",
            "download",
            "preprocess",
            "validate",
            "leakage",
            "baseline",
            "train",
            "evaluate",
            "compare-routing",
            "export",
            "collection",
            "collection-check",
            "intent-candidates",
            "import-manual",
            "report",
        ),
    )
    parser.add_argument(
        "--dataset", choices=[entry["key"] for entry in config("dataset_mission")["datasets"]]
    )
    parser.add_argument("--task", choices=("asr", "nlu", "wake-word", "tts"), default="nlu")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-hours", type=float, default=5)
    parser.add_argument("--max-download-gb", type=float)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--eval-samples", type=int, default=24)
    parser.add_argument("--asr-backend", choices=("native", "transformers"), default="native")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--release")
    parser.add_argument("--authorized", action="store_true")
    args = parser.parse_args()
    if args.profile == "full" and (not args.dataset or args.max_download_gb is None):
        parser.error("full requires --dataset and an explicit --max-download-gb")
    if (
        args.eval_samples < 1
        or args.max_hours <= 0
        or (args.max_download_gb is not None and args.max_download_gb <= 0)
    ):
        parser.error("sample, hour and gigabyte limits must be positive")
    return args


def run(args):
    stage = args.stage or ("sources" if args.profile == "metadata-only" else "download")
    if args.dry_run and stage not in {"sources", "download", "import-manual"}:
        return {"stage": stage, "dataset": args.dataset, "task": args.task, "writes": False}
    if stage == "environment":
        return environment()
    if stage == "sources" or (stage == "download" and args.profile == "metadata-only"):
        from scripts.mission_sources import run as inspect_all

        if args.dry_run:
            return [
                {"key": row["key"], "source": row["source"]}
                for row in config("dataset_mission")["datasets"]
                if not args.dataset or row["key"] == args.dataset
            ]
        return [{k: row[k] for k in ("key", "status")} for row in inspect_all(args.dataset)]
    if stage == "download":
        from scripts.mission_download import run as acquire

        return acquire(
            args.profile,
            args.dataset,
            args.max_hours,
            args.max_download_gb or 5,
            args.seed,
            args.resume,
            args.dry_run,
        )
    if stage == "preprocess":
        from scripts.mission_asr import index_all
        from scripts.mission_preprocess import run as preprocess

        return (
            index_all(args.dataset, args.resume)
            if args.task == "asr" and args.dataset in {"casablanca", "gigaspeechbench"}
            else preprocess(args.dataset, args.resume)
        )
    if stage == "validate":
        from jsonschema import Draft202012Validator

        from scripts.mission_preprocess import MANIFESTS, json_lines

        schema = Draft202012Validator(read(ROOT / "data/manifests/mission_audio.schema.json"))
        counts = {}
        for path in MANIFESTS.glob("*.jsonl"):
            count = 0
            for row in json_lines(path):
                schema.validate(row)
                count += 1
            counts[path.stem] = count
        if not counts:
            raise ValueError("No mission manifests have been generated")
        return counts
    if stage == "leakage":
        from scripts.mission_preprocess import audit

        result = audit()
        result["cross_partition_waveform_review"].pop("comparisons", None)
        return {
            key: len(value) if isinstance(value, list) and key != "coverage" else value
            for key, value in result.items()
        }
    if stage in {"baseline", "train", "evaluate"} and args.task == "nlu":
        from ml.decision_models.text_baseline import evaluate

        result = read(REPORTS / "decision_model_metrics.json", {}) if args.resume else {}
        if (
            result.get("seed") != args.seed
            or not (CACHE / "dataset-mission/decision-baseline.joblib").is_file()
        ):
            result = evaluate(args.seed)
        return {
            key: {"accuracy": item["accuracy"], "macro_f1": item["macro_f1"]}
            for key, item in result["models"].items()
        }
    if stage in {"baseline", "evaluate"} and args.task == "asr":
        from scripts.mission_asr import evaluate

        return evaluate(
            args.eval_samples, args.seed, args.dataset or "casablanca", args.asr_backend
        )["models"]
    if stage == "export" and args.task == "nlu":
        from scripts.mission_export import export

        return export(args.seed)
    if stage == "compare-routing":
        from scripts.mission_routing_eval import evaluate

        return evaluate(args.seed, args.eval_samples)
    if stage == "intent-candidates":
        from scripts.mission_intents import create

        return create()
    if stage in {"collection", "collection-check"}:
        from scripts.mission_collection import create_plan, validate_batch

        if stage == "collection":
            return {"prompt_plan": create_plan(args.seed).relative_to(ROOT).as_posix()}
        if not args.input:
            raise ValueError("Provide a private collection ledger using --input")
        return validate_batch(args.input.resolve(), args.seed)
    if stage == "import-manual":
        from scripts.mission_manual import import_package

        if not args.input:
            raise ValueError("Provide the approved publisher inventory using --input")
        return import_package(
            args.dataset, args.input.resolve(), args.release, args.authorized, args.dry_run
        )
    if stage == "report":
        from scripts.mission_reports import generate

        return generate()
    raise ValueError(
        f"{stage} for {args.task} requires an eligible dataset or an implemented task adapter"
    )


if __name__ == "__main__":
    try:
        print(json.dumps(run(arguments()), ensure_ascii=True, indent=2))
    except (ValueError, OSError) as error:
        raise SystemExit(str(error)) from error
