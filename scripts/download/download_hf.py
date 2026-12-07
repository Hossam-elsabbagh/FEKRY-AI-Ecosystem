"""Fetch or stream a selected, approved Hugging Face dataset."""

from scripts.common import config
from scripts.mission_pipeline import arguments, run

if __name__ == "__main__":
    args = arguments()
    keys = {entry["key"] for entry in config("dataset_mission")["datasets"] if "repo" in entry}
    if args.dataset not in keys:
        raise SystemExit("Select a registered Hugging Face source with --dataset.")
    args.stage = "download"
    result = run(args)
    if isinstance(result, dict) and result[args.dataset]["status"] in {"FAILED", "BLOCKED"}:
        raise SystemExit(1)
