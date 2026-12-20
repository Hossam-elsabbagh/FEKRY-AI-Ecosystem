"""Verify and index the publisher's ArzEn and ZAEBUC speech archives."""

import argparse
import math
import shutil
import stat
import wave
from collections import Counter
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from scripts.acquisition import require_space
from scripts.common import ROOT, write

RELEASES = {
    "arzen": "ArzEn_SpeechCorpus_1.0",
    "zaebuc": "ZAEBUC-Spoken-corpus-1.0",
}


def read_table(path):
    rows = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            key, value = line.split(maxsplit=1)
            if key in rows:
                raise ValueError(f"{path}: duplicate ID {key}")
            rows[key] = value
    return rows


def prepare_segments(key, recordings_index=None):
    release_dir = ROOT / "data/raw" / key / RELEASES[key]
    if key == "arzen":
        source = release_dir / "ASR_files"
        splits = {}
        for split in ("train", "dev", "test"):
            for speaker_recording in (release_dir / "splits" / split).read_text().split():
                if splits.setdefault(speaker_recording, split) != split:
                    raise ValueError(f"Recording ID {speaker_recording} crosses publisher splits")
    else:
        source = release_dir / "Zaebuc-s-1.0-transcripts+annotations/ASR_files"
        splits = read_table(release_dir / "Zaebuc-s-1.0-splits/version1_dev_test_splits")
    transcripts = read_table(source / "text")
    speakers = read_table(source / "utt2spk")
    segments = read_table(source / "segments")
    recordings = read_table(source / "wav.scp")
    if transcripts.keys() != segments.keys() or speakers.keys() != segments.keys():
        raise ValueError("Publisher transcript, speaker and segment IDs do not match")
    rows = []
    counts = Counter()
    for utterance, segment in segments.items():
        recording, start, end = segment.split()
        start, end = float(start), float(end)
        if not (math.isfinite(end) and 0 <= start < end):
            raise ValueError(f"Invalid time bounds for {utterance}")
        if key == "arzen":
            audio = release_dir / "recordings" / PurePosixPath(recordings[recording]).name
            session = audio.stem
        else:
            prefix = f"<CORPUS_DIR>/{RELEASES[key]}/"
            if not recordings[recording].startswith(prefix):
                raise ValueError(f"Unexpected publisher audio path for {recording}")
            relative = recordings[recording].removeprefix(prefix)
            audio = release_dir / relative
            session = audio.parent.name
        relative_audio = audio.resolve().relative_to(ROOT).as_posix()
        if recordings_index is not None:
            duration = recordings_index.get(relative_audio)
            if duration is None or end > duration + 0.02:
                raise ValueError(f"Missing audio or invalid duration for {utterance}")
        split = splits.get(recording if key == "arzen" else session)
        counts[split or "unspecified"] += 1
        rows.append(
            {
                "utterance_id": utterance,
                "speaker_id": speakers[utterance],
                "session_id": session,
                "publisher_split": split,
                "audio_path": relative_audio,
                "start_seconds": start,
                "end_seconds": end,
                "transcript": transcripts[utterance],
            }
        )
    output = ROOT / "data/processed" / key
    write(output / "segments.json", rows)
    audio_paths = {row["audio_path"] for row in rows}
    audio_splits = {}
    for row in rows:
        audio_splits.setdefault(row["audio_path"], set()).add(row["publisher_split"])
    stats = {
        "segments": len(rows),
        "publisher_splits": dict(counts),
        "referenced_recordings": len(audio_paths),
        "available_recordings": sum((ROOT / path).is_file() for path in audio_paths),
        "recordings_shared_across_publisher_splits": sum(
            len(splits - {None}) > 1 for splits in audio_splits.values()
        ),
    }
    write(output / "segment_summary.json", stats)
    return stats


def extract_archive(archive_path, destination, release):
    with ZipFile(archive_path) as archive:
        files = {}
        for info in archive.infolist():
            path = PurePosixPath(info.filename)
            if info.is_dir() or not path.parts or path.parts[0] == "__MACOSX":
                continue
            if path.parts[0] != release or ".." in path.parts or "\\" in info.filename:
                raise ValueError(f"Unexpected ZIP member: {info.filename}")
            if stat.S_ISLNK(info.external_attr >> 16) or ":" in info.filename:
                raise ValueError(f"Unsafe ZIP member: {info.filename}")
            if not path.name.startswith("."):
                target = destination.joinpath(*path.parts)
                if target in files:
                    raise ValueError(f"Duplicate ZIP member: {info.filename}")
                files[target] = info
        require_space(ROOT, sum(info.file_size for info in files.values()))
        for target, info in files.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(f"{target.name}.extracting")
            try:
                with archive.open(info) as source, temporary.open("wb") as output:
                    shutil.copyfileobj(source, output)
                temporary.replace(target)
            finally:
                temporary.unlink(missing_ok=True)
    return sorted(files)


def prepare(key, archive_path=None):
    release = RELEASES[key]
    destination = ROOT / "data/raw" / key
    files = extract_archive(archive_path or destination / f"{release}.zip", destination, release)
    recordings = []
    metadata = []
    durations = Counter()
    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        if path.suffix.lower() != ".wav":
            metadata.append(relative)
            continue
        with wave.open(str(path)) as audio:
            rate = audio.getframerate()
            duration = audio.getnframes() / rate
            durations[rate] += duration
            recordings.append(
                {
                    "path": relative,
                    "sample_rate": rate,
                    "channels": audio.getnchannels(),
                    "duration_seconds": round(duration, 6),
                }
            )
    output = ROOT / "data/processed" / key
    write(output / "recordings.json", recordings)
    summary = {
        "dataset": key,
        "release": release,
        "recordings": len(recordings),
        "recorded_hours_by_sample_rate": {
            rate: round(seconds / 3600, 3) for rate, seconds in durations.items()
        },
        "metadata_files": metadata,
        "annotation_index": prepare_segments(
            key, {row["path"]: row["duration_seconds"] for row in recordings}
        ),
    }
    write(output / "summary.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=RELEASES)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--metadata-only", action="store_true")
    arguments = parser.parse_args()
    print(
        prepare_segments(arguments.dataset)
        if arguments.metadata_only
        else prepare(arguments.dataset, arguments.archive)
    )
