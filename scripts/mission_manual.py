"""Import traceable, externally authorized source files without altering originals."""

import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile

from scripts.acquisition import publish, require_space, safe_path, sha256
from scripts.common import ROOT, config, write
from scripts.mission_download import RAW
from scripts.mission_preprocess import json_lines, manifest_row, write_manifest


def import_package(dataset, inventory, release, authorized, dry_run=False):
    entries = {entry["key"]: entry for entry in config("dataset_mission")["datasets"]}
    if dataset not in entries or entries[dataset]["access"] not in {"manual", "review"}:
        raise ValueError("Use the registered manual acquisition route")
    if not authorized or not release:
        raise ValueError(
            "Pass --authorized only after verifying the package and intended-use rights"
        )
    entry = entries[dataset]
    entry = {**entry, "revision": release}
    destination = safe_path(RAW, f"{dataset}/{release}")
    if destination.name != release:
        raise ValueError("Release must be a single safe path component")
    directory = inventory.parent
    sources = []
    rows = []
    for item in json_lines(inventory):
        source = safe_path(directory, item["file"])
        target = safe_path(destination, item["file"])
        if not source.is_file() or not item.get("source_id"):
            raise ValueError("Source file and publisher recording identifier are required")
        digest = sha256(source)
        if item.get("sha256") and digest != item["sha256"]:
            raise ValueError("Source does not match the provided checksum")
        if target.exists() and sha256(target) != digest:
            raise OSError("Existing raw file differs from the proposed import")
        sources.append((source, target, digest))
        rows.append(
            manifest_row(
                entry,
                str(item["source_id"]),
                transcript=item.get("text"),
                audio_path=target.relative_to(ROOT).as_posix(),
                split=None,
                original_split=item.get("original_split"),
                speaker_id=item.get("speaker_id"),
                session_id=item.get("conversation_id"),
                sampling_rate=item.get("sample_rate"),
                channel_id=item.get("channel_id"),
                source_sha256=digest,
                allowed_use="pending_task_review",
            )
        )
    if len(rows) != len({row["sample_id"] for row in rows}):
        raise ValueError(
            "Publisher recording IDs must be unique, including channel where applicable"
        )
    size = sum(source.stat().st_size for source, target, _ in sources if not target.exists())
    if dry_run:
        return {"dataset": dataset, "files": len(sources), "bytes_to_copy": size}
    require_space(ROOT, size)
    for source, target, digest in sources:
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            temporary = Path(stream.name)
            with source.open("rb") as original:
                shutil.copyfileobj(original, stream)
        try:
            if sha256(temporary) != digest:
                raise OSError("Raw file changed during the copy")
            publish(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    write(
        destination / "import_receipt.json",
        {"dataset": dataset, "release": release, "files": len(sources)},
    )
    return write_manifest(f"{dataset}-manual", rows)
