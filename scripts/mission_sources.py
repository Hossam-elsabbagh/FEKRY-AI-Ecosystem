"""Collect publisher metadata without resolving or downloading audio files."""

import csv
from datetime import UTC, datetime
from urllib.parse import quote

import requests

from scripts.common import CACHE, ROOT, config, write

REPORTS = ROOT / "reports"
SOURCE_METADATA = CACHE / "dataset-mission" / "source_metadata.json"


def inspect_source(entry):
    result = {**entry, "checked_at": datetime.now(UTC).isoformat(), "files": []}
    if entry["access"] == "local":
        return {
            **result,
            "status": "REQUIRES_MANUAL_ACCESS",
            "detail": "Consent-based collection pending",
        }
    url = entry["source"]
    if "repo" in entry:
        url = f"https://huggingface.co/api/datasets/{entry['repo']}"
        if entry.get("revision"):
            url += f"/revision/{quote(entry['revision'], safe='')}"
        url += "?blobs=true"
    try:
        response = requests.get(url, timeout=(10, 25), stream="repo" not in entry)
        with response:
            result["http_status"] = response.status_code
            if response.status_code in (401, 403):
                status = (
                    "REQUIRES_MANUAL_ACCESS"
                    if entry["access"] == "manual"
                    else "REQUIRES_AUTHENTICATION"
                )
                return {**result, "status": status, "detail": "Anonymous metadata probe denied"}
            response.raise_for_status()
            if "repo" in entry:
                info = response.json()
                card = info.get("cardData") or {}
                files = [
                    {
                        "path": item["rfilename"],
                        "bytes": item.get("size"),
                        "sha256": (item.get("lfs") or {}).get("sha256"),
                    }
                    for item in info.get("siblings", [])
                ]
                result.update(
                    revision=info.get("sha"),
                    publisher_license=card.get("license"),
                    gated=info.get("gated"),
                    configurations=card.get("configs"),
                    files=files,
                )
                if result["revision"]:
                    result["pinned_page"] = f"{entry['source']}/tree/{quote(result['revision'])}"
    except requests.RequestException as error:
        status = "REQUIRES_MANUAL_ACCESS" if entry["access"] == "manual" else "FAILED"
        return {**result, "status": status, "detail": f"Source probe: {type(error).__name__}"}
    if entry["access"] == "manual":
        status = "REQUIRES_MANUAL_ACCESS"
    elif result.get("gated"):
        status = "REQUIRES_AUTHENTICATION"
    elif entry["access"] == "approved":
        status = "STREAMING_READY"
    else:
        status = "LICENSE_REVIEW_REQUIRED"
    return {**result, "status": status, "detail": entry["notes"]}


def run(dataset=None):
    entries = config("dataset_mission")["datasets"]
    selected = [row for row in entries if dataset is None or row["key"] == dataset]
    if not selected:
        raise ValueError(f"Unknown dataset: {dataset}")
    rows = []
    for entry in selected:
        row = inspect_source(entry)
        rows.append(row)
        print(f"{row['key']}: {row['status']} ({len(row['files'])} file entries)", flush=True)
    if dataset is None:
        write(SOURCE_METADATA, rows)
        write(
            REPORTS / "source_metadata.json",
            [
                {
                    **{
                        key: value
                        for key, value in row.items()
                        if key not in {"files", "configurations"}
                    },
                    "file_count": len(row["files"]),
                    "known_bytes": sum(file["bytes"] or 0 for file in row["files"]),
                }
                for row in rows
            ],
        )
        with (REPORTS / "dataset_inventory.csv").open("w", encoding="utf-8", newline="") as stream:
            fields = [
                "key",
                "name",
                "source",
                "revision",
                "publisher_license",
                "status",
                "allowed_use",
                "file_count",
                "known_bytes",
                "detail",
            ]
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        **row,
                        "file_count": len(row["files"]),
                        "known_bytes": sum(file["bytes"] or 0 for file in row["files"]),
                    }
                )
    return rows


if __name__ == "__main__":
    run()
