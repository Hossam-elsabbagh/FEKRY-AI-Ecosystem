if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hashlib
import tarfile

from scripts.acquisition import record, sha256
from scripts.common import ROOT, read, write
from scripts.inspect_datasets import MANIFESTS, inspect


def validate():
    reports = {item["id"]: item for item in inspect()}
    registry_path = MANIFESTS / "dataset_registry.json"
    entries = read(registry_path, [])
    for entry in entries:
        if entry["download_status"] not in {"DOWNLOADED", "PARTIALLY DOWNLOADED"}:
            continue
        integrity = all(
            (ROOT / file["path"]).is_file() and sha256(ROOT / file["path"]) == file["sha256"]
            for file in entry["files"]
        )
        entry["validation_status"] = (
            "PASSED"
            if integrity
            and entry["files"]
            and reports[entry["id"]]["status"].startswith("INSPECTED")
            else "REVIEW REQUIRED"
        )
        if entry["key"] == "massive" and integrity:
            base = ROOT / entry["local_path"]
            expected = set(entry["extract_only"])
            checks = []
            with tarfile.open(base / entry["archive"]) as archive:
                for member in archive.getmembers():
                    if member.isfile() and member.name.rsplit("/", 1)[-1] in expected:
                        path = base / "release" / member.name
                        if not path.is_file():
                            continue
                        with archive.extractfile(member) as stream:
                            original = hashlib.file_digest(stream, "sha256").hexdigest()
                        item = record(path, "matched_publisher_archive")
                        if item["sha256"] == original:
                            checks.append(item)
            entry["extracted_files"] = checks
            if {item["path"].rsplit("/", 1)[-1] for item in checks} != expected:
                entry["validation_status"] = "REVIEW REQUIRED"
        print(entry["id"], entry["validation_status"])
    write(registry_path, entries)
    return entries


if __name__ == "__main__":
    raise SystemExit(any(row["validation_status"] == "REVIEW REQUIRED" for row in validate()))
