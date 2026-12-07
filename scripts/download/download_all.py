"""Run the acquisition profiles for the registered sources."""

from scripts.mission_pipeline import arguments, run

if __name__ == "__main__":
    args = arguments()
    args.stage = "download"
    result = run(args)
    if isinstance(result, dict) and any(row["status"] == "FAILED" for row in result.values()):
        raise SystemExit(1)
