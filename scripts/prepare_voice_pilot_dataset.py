"""Prepare the private three-speaker FEKRY pilot without training models."""

import csv
import json
import re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

import numpy as np
import soundfile as sf

from ml.preprocessing.audio.quality import canonical_hash, coarse_fingerprint, convert, inspect
from ml.preprocessing.text.egyptian import normalize
from scripts.acquisition import safe_path, sha256
from scripts.common import ROOT, config, write
from scripts.mission_overlap import waveform_score

PILOT = ROOT / "datasets/voice_pilot"
SOURCES = {
    "Speaker_001": "metadata.jsonl",
    "Speaker_002": "speaker_002_metadata.jsonl",
    "Speaker_003": "speaker_003_metadata.jsonl",
}
SPLITS = dict(zip(SOURCES, ("train", "validation", "test"), strict=True))
WAKE_LABELS = {"Wake_Word_Positive": 1, "Wake_Word_Negative": 0}
PHRASE = re.compile(r"(?<!\w)(?:يا\s*فكر[يى]|ya\s+f[eia]kr[yie])(?!\w)", re.IGNORECASE)
RATE = 16000


def read_sources(root):
    for speaker, filename in SOURCES.items():
        path = root / "metadata" / filename
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row["speaker_id"] != speaker:
                raise ValueError(f"Unexpected speaker in {filename}")
            yield row


def prepare_clip(root, row, settings):
    key, category = row["recording_id"], row["recording_type"]
    if category not in {"ASR", *WAKE_LABELS}:
        raise ValueError(f"Unrecognized recording type for {key}")
    if not re.fullmatch(r"SPK[0-9]{3}_(?:ASR|WAKE_POS|WAKE_NEG)_[0-9]{3}", key):
        raise ValueError(f"Invalid ID: {key}")
    label = WAKE_LABELS.get(category)
    verified = row["transcript_review_status"] == "VERIFIED" and bool(
        (row.get("actual_transcript") or "").strip()
    )
    raw_text = row.get("actual_transcript") if verified else None
    text = normalize(raw_text, "nlu") if raw_text else None
    prepared = {
        "recording_id": key,
        "speaker_id": row["speaker_id"],
        "recording_type": category,
        "task": "asr" if label is None else "wake_word",
        "speaker_split": SPLITS[row["speaker_id"]],
        "source_audio": row["processed_path"],
        "source_sha256": row["processed_hash"],
        "audio_path": None,
        "reference_text": raw_text,
        "normalized_text": text,
        "reference_verified": verified,
        "wake_word_label": label,
        "wake_label_text_agrees": None,
        "audio_quality": None,
        "flags": [],
        "duplicate_of": None,
    }
    if not verified:
        prepared["flags"].append("unverified_transcript")
    if label is not None and verified:
        agrees = bool(PHRASE.search(text)) == bool(label)
        prepared["wake_label_text_agrees"] = agrees
        if not agrees:
            prepared["flags"].append("wake_label_transcript_mismatch")
    supplied_label = row.get("wake_word_label")
    if supplied_label is not None and supplied_label != label:
        prepared["flags"].append("wake_label_source_mismatch")
    try:
        path = safe_path(root, row["processed_path"])
        if sha256(path) != row["processed_hash"]:
            raise ValueError("source_checksum_mismatch")
        samples, source_rate = sf.read(path, dtype="float32", always_2d=True)
        mono, original_quality = inspect(samples, source_rate, settings)
        pcm = convert(mono, source_rate, RATE)
        _, quality = inspect(pcm.astype(np.float32)[:, None] / 32768, RATE, settings)
        flagged = set(original_quality["quality_flags"]) | set(quality["quality_flags"])
        quality["quality_flags"] = sorted(flagged)
        quality["silence_ratio"] = 1 - quality["active_ratio"]
        # Silence and quiet background are useful negative examples, provided the label was reviewed.
        if label == 0:
            flagged.discard("insufficient_active_audio")
        prepared["flags"].extend(sorted(flagged))
        target = safe_path(root, f"prepared/audio/{row['speaker_id']}/{category}/{key}.wav")
        target.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=target.parent) as directory:
            temp = Path(directory) / "audio.wav"
            sf.write(temp, pcm, RATE, subtype="PCM_16")
            info = sf.info(temp)
            assert (info.samplerate, info.channels, info.subtype, info.frames) == (
                RATE,
                1,
                "PCM_16",
                len(pcm),
            )
            temp.replace(target)
        prepared.update(
            audio_path=target.relative_to(root).as_posix(),
            source_sample_rate=source_rate,
            source_channels=samples.shape[1],
            sample_rate=RATE,
            channels=1,
            bit_depth=16,
            audio_sha256=sha256(target),
            pcm_sha256=canonical_hash(pcm),
            audio_quality=quality,
        )
        return prepared, pcm
    except (OSError, RuntimeError, ValueError, TypeError) as error:
        prepared["flags"].append("unusable_audio")
        prepared["audio_error"] = str(error)
        return prepared, None


def deduplicate(rows, signals):
    groups = defaultdict(list)
    for row in rows:
        if row.get("pcm_sha256"):
            groups[row["pcm_sha256"]].append(row)
    exact = []
    candidates = []
    for group in groups.values():
        candidates.append(group[0])
        if len(group) < 2:
            continue
        exact.append([r["recording_id"] for r in group])
        comparable = {
            (r["speaker_id"], r["task"], r["wake_word_label"], r["normalized_text"]) for r in group
        }
        if len(comparable) > 1:
            for row in group:
                row["flags"].append("duplicate_with_conflicting_metadata")
        else:
            keeper = min(group, key=lambda row: (bool(row["flags"]), row["recording_id"]))
            for row in group:
                if row is not keeper:
                    row["duplicate_of"] = keeper["recording_id"]
                    row["flags"].append("exact_duplicate")

    fingerprints = {
        row["recording_id"]: coarse_fingerprint(signals[row["recording_id"]]) for row in candidates
    }
    checked, near = 0, []
    for left, right in combinations(candidates, 2):
        a, b = left["recording_id"], right["recording_id"]
        fa, fb = fingerprints[a], fingerprints[b]
        if (
            not fa
            or not fb
            or abs(len(signals[a]) - len(signals[b])) > RATE * 0.12
            or (int(fa, 16) ^ int(fb, 16)).bit_count() > 2
        ):
            continue
        checked += 1
        score = waveform_score(signals[a][::2], signals[b][::2], 960)
        if score >= 0.97:
            near.append(
                {
                    "ids": [a, b],
                    "waveform_score": round(score, 6),
                    "cross_speaker": left["speaker_id"] != right["speaker_id"],
                }
            )
            left["flags"].append("near_duplicate_review")
            right["flags"].append("near_duplicate_review")
    return exact, near, checked


def jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        dir=path.parent, delete=False, mode="w", encoding="utf-8", newline="\n"
    ) as stream:
        temporary = Path(stream.name)
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def run(root=PILOT):
    output = root / "prepared"
    settings = config("training")["audio"]
    rows, signals = [], {}
    for source in read_sources(root):
        row, signal = prepare_clip(root, source, settings)
        rows.append(row)
        if signal is not None:
            signals[row["recording_id"]] = signal
    ids = {row["recording_id"] for row in rows}
    if len(ids) != len(rows):
        raise ValueError("Duplicate recording identifiers in metadata")
    exact, near, checked = deduplicate(rows, signals)
    for row in rows:
        row["flags"] = sorted(set(row["flags"]))
        row["eligible"] = bool(row["audio_path"]) and not row["flags"]
    jsonl(output / "manifest.jsonl", rows)
    jsonl(output / "manual_review.jsonl", [row for row in rows if row["flags"]])
    splits = {}
    for task in ("asr", "wake_word"):
        splits[task] = {}
        for speaker, split in SPLITS.items():
            selected = [
                r
                for r in rows
                if r["eligible"] and r["task"] == task and r["speaker_id"] == speaker
            ]
            assert selected, (task, split)
            assert len({r["pcm_sha256"] for r in selected}) == len(selected)
            jsonl(output / "splits" / task / f"{split}.jsonl", selected)
            splits[task][split] = {"speaker": speaker, "rows": len(selected)}
            if task == "wake_word":
                splits[task][split]["labels"] = dict(
                    Counter(r["wake_word_label"] for r in selected)
                )
    accepted_hashes = [r["pcm_sha256"] for r in rows if r["eligible"]]
    assert len(accepted_hashes) == len(set(accepted_hashes))
    with (output / "manual_review.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["recording_id", "speaker_id", "recording_type", "flags", "duplicate_of"])
        writer.writerows(
            [
                r["recording_id"],
                r["speaker_id"],
                r["recording_type"],
                "; ".join(r["flags"]),
                r["duplicate_of"],
            ]
            for r in rows
            if r["flags"]
        )
    summary = {
        "recordings": len(rows),
        "prepared_wav": len(signals),
        "verified_references": sum(r["reference_verified"] for r in rows),
        "eligible": sum(r["eligible"] for r in rows),
        "excluded_from_splits": sum(not r["eligible"] for r in rows),
        "source_sample_rates": dict(Counter(r.get("source_sample_rate") for r in rows)),
        "flags": dict(Counter(flag for r in rows for flag in r["flags"])),
        "exact_pcm_duplicate_groups": exact,
        "near_duplicate_candidates_checked": checked,
        "near_duplicate_matches": near,
        "splits": splits,
        "split_note": "One speaker per split. Test speaker stays held out from fitting and tuning.",
        "path_base": "Paths are relative to datasets/voice_pilot.",
        "training_started": False,
    }
    write(output / "summary.json", summary)
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
