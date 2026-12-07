"""Acquire reviewed, pinned Egyptian files with a bounded streaming pilot."""

import hashlib
import io
import json
import math
import random
import tarfile
import time
import wave
from contextlib import closing
from urllib.parse import quote

import requests

from scripts.acquisition import download, require_space, safe_path, sha256
from scripts.common import ROOT, config, read, write
from scripts.mission_sources import REPORTS, SOURCE_METADATA

RAW = ROOT / "data/raw/mission"


def selected_files(entry, metadata):
    if not entry.get("prefix") or entry.get("revision") != metadata.get("revision"):
        raise ValueError("A pinned revision and explicit file scope are required")
    return sorted(
        (f for f in metadata["files"] if f["path"].startswith(entry["prefix"])),
        key=lambda f: f["path"],
    )


def resolve(entry, path):
    return f"{entry['source']}/resolve/{entry['revision']}/{quote(path, safe='/')}"


def pairs(archive):
    pending = {}
    for member in archive:
        if member.isdir():
            continue
        if not member.isfile():
            raise ValueError("Unexpected non-file TAR member")
        stem, _, suffix = member.name.rpartition(".")
        if suffix not in {"wav", "json"}:
            continue
        if member.size > (128 * 1024 * 1024 if suffix == "wav" else 1024 * 1024):
            raise ValueError("TAR member exceeds the audio or metadata limit")
        pair = pending.setdefault(stem, {})
        if suffix in pair or len(pending) > 64:
            raise ValueError("TAR has duplicate members or too many incomplete pairs")
        with closing(archive.extractfile(member)) as stream:
            pair[suffix] = stream.read()
        if pair.keys() == {"wav", "json"}:
            yield stem, pair["wav"], pair["json"]
            del pending[stem]
    if pending:
        raise ValueError("Incomplete WAV/JSON pairs at end of archive")


class BudgetedReader:
    def __init__(self, stream, budget):
        self.stream = stream
        self.budget = budget

    def read(self, size):
        if not self.budget[0]:
            raise OSError("Streaming byte budget exhausted before the hour target")
        chunk = self.stream.read(min(size, self.budget[0]))
        self.budget[0] -= len(chunk)
        return chunk


def pilot(session, entry, files, hours, max_bytes, seed, resume, dry_run):
    if hours <= 0 or not files:
        raise ValueError("Pilot requires a positive hour target and eligible TAR files")
    count = min(max(5, math.ceil(hours / 5)), len(files))
    rng = random.Random(seed)
    strata = [files[i * len(files) // count : (i + 1) * len(files) // count] for i in range(count)]
    chosen = [rng.choice(stratum) for stratum in strata]
    if dry_run:
        return {
            "status": "STREAMING_READY",
            "paths": [f["path"] for f in chosen],
            "target_hours": hours,
        }
    destination = RAW / entry["key"] / entry["revision"] / "pilot"
    destination.mkdir(parents=True, exist_ok=True)
    require_space(destination, max_bytes)
    index_path = destination / f"index-{seed}-{hours:g}.json"
    saved = read(index_path, {})
    if saved and not resume:
        raise OSError("Pilot index already exists. Pass --resume to verify and reuse it.")
    budget = [max_bytes]
    published = {}
    for shard in chosen:
        shard_path = shard["path"]
        existing = saved.get(shard_path, [])
        if existing and sum(row["seconds"] for row in existing) >= hours * 3600 / count:
            for row in existing:
                for key in ("wav", "json"):
                    if sha256(ROOT / row[key]) != row[f"{key}_sha256"]:
                        raise OSError(f"Integrity check failed in {shard_path}")
            published[shard_path] = existing
            continue
        for attempt in range(3):
            rows = []
            seconds = 0.0
            try:
                with session.get(
                    resolve(entry, shard_path), stream=True, timeout=(15, 90)
                ) as response:
                    response.raise_for_status()
                    with tarfile.open(
                        fileobj=BudgetedReader(response.raw, budget), mode="r|*"
                    ) as archive:
                        for source, wav_bytes, json_bytes in pairs(archive):
                            metadata = json.loads(json_bytes)
                            if (
                                metadata.get("dialect") != "EGY"
                                or not metadata.get("text", "").strip()
                            ):
                                continue
                            try:
                                with wave.open(io.BytesIO(wav_bytes), "rb") as audio:
                                    duration = audio.getnframes() / audio.getframerate()
                            except (wave.Error, EOFError):
                                continue
                            digest = hashlib.sha256(f"{shard_path}/{source}".encode()).hexdigest()
                            row = {"source": metadata.get("id") or source, "seconds": duration}
                            for key, payload in (("wav", wav_bytes), ("json", json_bytes)):
                                path = destination / f"{digest}.{key}"
                                fingerprint = hashlib.sha256(payload).hexdigest()
                                if path.exists() and sha256(path) != fingerprint:
                                    raise OSError(
                                        "Pilot sample conflicts with an existing raw file"
                                    )
                                if not path.exists():
                                    temporary = path.with_suffix(f".{key}.part")
                                    temporary.write_bytes(payload)
                                    temporary.replace(path)
                                row.update(
                                    {
                                        key: path.relative_to(ROOT).as_posix(),
                                        f"{key}_sha256": fingerprint,
                                    }
                                )
                            rows.append(row)
                            seconds += duration
                            if seconds >= hours * 3600 / count:
                                break
                break
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
        published[shard_path] = rows
        write(index_path, {**saved, **published})
        print(f"{shard_path}: {seconds / 3600:.3f} h, {len(rows)} pairs", flush=True)
    rows = [row for group in published.values() for row in group]
    seconds = sum(row["seconds"] for row in rows)
    return {
        "status": "PARTIALLY_DOWNLOADED",
        "pairs": len(rows),
        "audio_hours": seconds / 3600,
        "target_met": seconds >= hours * 3600,
        "transferred_bytes": max_bytes - budget[0],
        "index": index_path.relative_to(ROOT).as_posix(),
    }


def run(
    profile, dataset=None, max_hours=5, max_download_gb=5, seed=42, resume=False, dry_run=False
):
    metadata = {row["key"]: row for row in read(SOURCE_METADATA, [])}
    entries = [
        e for e in config("dataset_mission")["datasets"] if not dataset or e["key"] == dataset
    ]
    if not entries or not metadata:
        raise ValueError("Run metadata-only first and select a registered dataset")
    if profile == "full" and (not dataset or max_download_gb <= 0):
        raise ValueError("Full acquisition requires an explicit dataset and byte budget")
    cap = int(max_download_gb * 10**9)
    report_path = REPORTS / f"download_{profile}.json"
    previous = read(report_path, {}) if resume else {}
    pilot_results = read(REPORTS / "download_pilot.json", {}) if resume else {}
    results = dict(previous)
    targets = (
        {"gigaspeech3", "voice-commands"}
        if profile == "pilot"
        else {"gigaspeech3", "voice-commands", "gigaspeechbench", "casablanca"}
    )
    with requests.Session() as session:
        for entry in entries:
            key = entry["key"]
            if entry["access"] != "approved":
                results[key] = {
                    "status": metadata[key]["status"],
                    "detail": metadata[key]["detail"],
                }
                continue
            if not dataset and key not in targets:
                continue
            try:
                files = selected_files(entry, metadata[key])
                if not files:
                    raise ValueError("No files match the verified Egyptian partition")
                if key == "gigaspeech3" and profile != "full":
                    result = pilot(session, entry, files, max_hours, cap, seed, resume, dry_run)
                else:
                    evaluation_subset = (
                        profile == "pilot" and entry["allowed_use"] == "evaluation_only"
                    )
                    if evaluation_subset:
                        files = files[:1]
                    if any(file["bytes"] is None for file in files):
                        raise ValueError("Unknown artifact sizes prevent storage preflight")
                    size = sum(file["bytes"] for file in files)
                    if size > cap:
                        raise OSError(f"{size:,} bytes exceeds remaining {cap:,}-byte budget")
                    if dry_run:
                        result = {
                            "status": "STREAMING_READY",
                            "bytes": size,
                            "file_count": len(files),
                        }
                    else:
                        require_space(ROOT, size)
                        prior_files = {
                            row["path"]: row
                            for result in (pilot_results, previous)
                            for row in result.get(key, {}).get("files", [])
                        }
                        acquired = []
                        for file in files:
                            path = safe_path(RAW / key / entry["revision"], file["path"])
                            print(f"{key}: {file['path']}", flush=True)
                            acquired.append(
                                download(
                                    session,
                                    {**file, "url": resolve(entry, file["path"])},
                                    path,
                                    prior_files.get(path.relative_to(ROOT).as_posix()),
                                )
                            )
                            results[key] = {"status": "PARTIALLY_DOWNLOADED", "files": acquired}
                            write(report_path, results)
                        result = {
                            "status": (
                                "PARTIALLY_DOWNLOADED"
                                if evaluation_subset
                                else "EVALUATION_ONLY"
                                if entry["allowed_use"] == "evaluation_only"
                                else "DOWNLOADED"
                            ),
                            "bytes": size,
                            "files": acquired,
                        }
                    cap -= size
                results[key] = result
                cap -= result.get("transferred_bytes", 0)
            except (OSError, ValueError, requests.RequestException, tarfile.TarError) as error:
                state = results.get(key, {})
                results[key] = {
                    **state,
                    "status": "PARTIALLY_DOWNLOADED" if state.get("files") else "FAILED",
                    "detail": type(error).__name__
                    if isinstance(error, requests.RequestException)
                    else str(error),
                }
            print(f"{key}: {results[key]['status']}", flush=True)
            if not dry_run:
                write(report_path, results)
    return results
