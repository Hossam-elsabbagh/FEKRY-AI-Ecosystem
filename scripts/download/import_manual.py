"""Import a publisher-authorized package using the mission import stage."""

import json

from scripts.mission_pipeline import arguments, run

if __name__ == "__main__":
    args = arguments()
    args.stage = "import-manual"
    print(json.dumps(run(args), indent=2))
