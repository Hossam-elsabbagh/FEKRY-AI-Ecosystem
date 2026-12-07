"""Build portable manifests and check canonical audio overlap."""

import hashlib
import json
import wave
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile

import soundfile as sf
from jsonschema import Draft202012Validator

from ml.preprocessing.audio.quality import canonical_hash, coarse_fingerprint, convert, inspect
from ml.preprocessing.text.egyptian import detected_script, normalize
from scripts.acquisition import publish, safe_path, sha256
from scripts.common import ROOT, config, read, write
from scripts.mission_download import RAW
from scripts.mission_sources import REPORTS

PROCESSED = ROOT / "data/processed/mission"
MANIFESTS = PROCESSED / "manifests"


def json_lines(path):
    with path.open(encoding="utf-8-sig") as stream:
        yield from (json.loads(line) for line in stream if line.strip())


def write_manifest(name, rows):
    MANIFESTS.mkdir(parents=True, exist_ok=True)
    target = MANIFESTS / f"{name}.jsonl"
    counts = Counter()
    duration = 0.0
    seen = set()
    check = Draft202012Validator(read(ROOT / "data/manifests/mission_audio.schema.json"))
    with NamedTemporaryFile(dir=target.parent, mode="w", encoding="utf-8", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            for row in rows:
                check.validate(row)
                if row["sample_id"] in seen:
                    raise ValueError(f"Duplicate sample identifier: {row['sample_id']}")
                seen.add(row["sample_id"])
                if row["audio_path"] and not safe_path(ROOT, row["audio_path"]).is_file():
                    raise ValueError("Manifest audio path does not point to an existing local file")
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                counts[row["quality_state"]] += 1
                duration += row["duration_seconds"] or 0
        except Exception:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    publish(temporary, target)
    return {
        "path": target.relative_to(ROOT).as_posix(),
        "counts": dict(counts),
        "audio_hours": duration / 3600,
    }


def manifest_row(dataset, source_id, *, transcript=None, audio_path=None, split=None, **metadata):
    return {
        "sample_id": hashlib.sha256(f"{dataset['key']}:{source_id}".encode()).hexdigest(),
        "dataset_name": dataset["key"],
        "dataset_revision": dataset.get("revision"),
        "source_recording_id": source_id,
        "audio_path": audio_path,
        "text_original": transcript,
        "text_normalized": normalize(transcript, "asr_train") if transcript is not None else None,
        "language": None,
        "dialect": None,
        "is_code_switched": None,
        "duration_seconds": None,
        "sampling_rate": None,
        "speaker_id": None,
        "session_id": None,
        "gender": None,
        "recording_environment": None,
        "intent": None,
        "entities": None,
        "split": split,
        "original_split": split,
        "transcript_quality": None,
        "is_synthetic": None,
        "license": dataset.get("license_review"),
        "allowed_use": dataset["allowed_use"],
        "quality_flags": [],
        "audio_hash": None,
        "near_fingerprint": None,
        "quality_state": "unassessed",
        **metadata,
    }


def pilot_rows(dataset, index_path):
    settings = config("training")["audio"]
    output = PROCESSED / "asr" / dataset["key"]
    output.mkdir(parents=True, exist_ok=True)
    for pairs in read(index_path).values():
        for sample in pairs:
            original = safe_path(ROOT, sample["wav"])
            metadata = read(safe_path(ROOT, sample["json"]))
            source = sample["source"]
            transcript = metadata["text"]
            row = manifest_row(
                dataset,
                source,
                transcript=transcript,
                audio_path=sample["wav"],
                split="train",
                dialect="eg",
                language="ar",
                transcript_quality="weak_machine",
                is_synthetic=False,
                original_audio_path=sample["wav"],
            )
            try:
                samples, rate = sf.read(original, dtype="float32", always_2d=True)
                mono, quality = inspect(samples, rate, settings, metadata.get("duration"))
                pcm = convert(mono, rate, settings["sample_rate"])
                row.update(
                    quality,
                    quality_state="rejected" if quality["quality_flags"] else "accepted",
                    sampling_rate=rate,
                    audio_hash=canonical_hash(pcm),
                    near_fingerprint=coarse_fingerprint(pcm),
                )
                if row["quality_state"] == "accepted":
                    destination = output / f"{row['sample_id']}.wav"
                    if not destination.exists():
                        temporary = destination.with_suffix(".part")
                        with wave.open(str(temporary), "wb") as audio:
                            audio.setparams(
                                (1, 2, settings["sample_rate"], 0, "NONE", "not compressed")
                            )
                            audio.writeframes(pcm.tobytes())
                        publish(temporary, destination)
                    row.update(
                        audio_path=destination.relative_to(ROOT).as_posix(),
                        sampling_rate=settings["sample_rate"],
                    )
            except (RuntimeError, OSError, ValueError, wave.Error) as error:
                row.update(
                    quality_flags=[f"decode_or_conversion_error:{type(error).__name__}"],
                    quality_state="rejected",
                )
            yield row


def command_rows(dataset):
    root = RAW / dataset["key"] / dataset["revision"] / dataset["prefix"]
    for path in sorted(root.glob("*.jsonl")):
        split = {"eval": "test", "validation": "validation", "test": "test", "train": "train"}.get(
            path.stem
        )
        for offset, item in enumerate(json_lines(path)):
            messages = item.get("messages") or []
            user = next(
                (turn.get("content") for turn in messages if turn.get("role") == "user"), None
            )
            if not isinstance(user, str) or not user.strip():
                continue
            reply = next(
                (turn.get("content") for turn in messages if turn.get("role") == "assistant"), None
            )
            try:
                structured = json.loads(reply) if isinstance(reply, str) else None
            except ValueError:
                structured = None
            source_label = structured.get("function") if isinstance(structured, dict) else None
            mapped = "CREATE_ALARM" if source_label == "set_alarm" else None
            yield manifest_row(
                dataset,
                f"{path.stem}:{offset}",
                transcript=user,
                split=split,
                dialect="eg",
                language="ar",
                is_code_switched=detected_script(user) == "arabic_latin",
                original_split=path.stem,
                original_payload=item,
                source_intent=source_label,
                intent=mapped,
                intent_mapping_version="2.0.0" if mapped else None,
                text_normalized=normalize(user, "nlu"),
            )


def run(dataset=None, resume=False):
    entries = {row["key"]: row for row in config("dataset_mission")["datasets"]}
    acquisition = read(REPORTS / "download_pilot.json", {})
    adapter = acquisition.get("gigaspeech3", {}).get("index")
    report_path = REPORTS / "preprocessing_metrics.json"
    sources = read(report_path, {}) if dataset or resume else {}
    if adapter and dataset in (None, "gigaspeech3"):
        inputs = {
            str(path.relative_to(ROOT)): sha256(path)
            for path in (
                ROOT / adapter,
                ROOT / "configs/training.yaml",
                ROOT / "ml/preprocessing/audio/quality.py",
                ROOT / "ml/preprocessing/text/egyptian.py",
                ROOT / "data/manifests/mission_audio.schema.json",
                Path(__file__),
            )
        }
        reusable = (
            resume
            and sources.get("gigaspeech3", {}).get("input_hashes") == inputs
            and all(
                (MANIFESTS / f"{name}.jsonl").is_file() for name in ("gigaspeech3", "asr_train")
            )
        )
        if not reusable:
            rows = list(pilot_rows(entries["gigaspeech3"], ROOT / adapter))
            sources["gigaspeech3"] = {**write_manifest("gigaspeech3", rows), "input_hashes": inputs}
            eligible = [row for row in rows if row["quality_state"] == "accepted"]
            sources["asr_train"] = write_manifest("asr_train", eligible)
    if dataset in (None, "voice-commands") and (RAW / "voice-commands").is_dir():
        sources["voice-commands"] = write_manifest(
            "voice-commands", command_rows(entries["voice-commands"])
        )
    write(report_path, sources)
    return sources


def audit():
    from scripts.mission_overlap import compare

    exact = defaultdict(list)
    candidates = defaultdict(list)
    source_groups = defaultdict(list)
    coverage = Counter()
    row_lookup = {}
    for path in sorted(MANIFESTS.glob("*.jsonl")):
        if path.stem in {"asr_train", "asr_evaluation"}:
            continue
        for row in json_lines(path):
            row_lookup[row["sample_id"]] = row
            coverage[(row["dataset_name"], bool(row["audio_hash"]))] += 1
            if row["audio_hash"]:
                exact[row["audio_hash"]].append(row)
            if row["near_fingerprint"] and row["duration_seconds"] is not None:
                key = (round(row["duration_seconds"] * 5), row["near_fingerprint"])
                candidates[key].append(row)
            if row["session_id"]:
                source_groups[(row["dataset_name"], row["session_id"])].append(row)

    def collisions(groups):
        return [
            [{key: row[key] for key in ("sample_id", "dataset_name", "split")} for row in rows]
            for rows in groups.values()
            if len(rows) > 1
        ]

    repeats = collisions(exact)
    approximate_repeats = collisions(candidates)

    def crosses_roles(group):
        splits = {row["split"] for row in group}
        return "train" in splits and bool(splits & {"test", "validation"})

    encroachments = [group for group in repeats if crosses_roles(group)]
    cross_candidates = [group for group in approximate_repeats if crosses_roles(group)]
    split_sessions = [
        {"dataset": dataset, "row_count": len(rows), "splits": sorted(splits)}
        for (dataset, _), rows in source_groups.items()
        if len(splits := {row["split"] for row in rows if row["split"]}) > 1
    ]
    result = {
        "exact_duplicate_groups": repeats,
        "train_eval_collisions": encroachments,
        "near_duplicate_candidates": approximate_repeats,
        "train_eval_near_candidate_groups": len(cross_candidates),
        "cross_partition_waveform_review": compare(cross_candidates, row_lookup),
        "known_sessions_crossing_splits": split_sessions,
        "coverage": [
            {"dataset": dataset, "audio_fingerprint_present": hashed, "rows": count}
            for (dataset, hashed), count in sorted(coverage.items())
        ],
    }
    write(REPORTS / "dataset_leakage_audit.json", result)
    return result
