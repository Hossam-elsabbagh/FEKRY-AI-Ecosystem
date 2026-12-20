if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import csv
import hashlib
import json
import re
import wave
from collections import Counter
from statistics import median

from scripts.common import RESULTS, ROOT, read, write

MANIFESTS = ROOT / "data/manifests"
SLOT = re.compile(r"\[([\w-]+)\s*:")
ARABIC = re.compile(r"[\u0600-\u06ff]")


def aggregate(records):
    valid = invalid = duplicates = 0
    columns = set()
    missing, intents, slots, languages, splits = (Counter() for _ in range(5))
    vocabulary = set()
    seen = set()
    lengths = []
    english_lengths = []
    for row in records:
        if row is None:
            missing["incomplete_or_invalid_row"] += 1
            invalid += 1
            continue
        valid += 1
        columns.update(row)
        missing.update(name for name, value in row.items() if value is None or value == "")
        for name, counter in (("intent", intents), ("locale", languages), ("partition", splits)):
            if row.get(name):
                counter[row[name]] += 1
        slots.update(SLOT.findall(row.get("annot_utt", "")))
        text = row.get("text", row.get("utt", row.get("arabic_text", "")))
        normalized = text.casefold().strip()
        key = (row.get("locale"), hashlib.sha256(normalized.encode("utf-8")).digest())
        duplicates += bool(normalized and key in seen)
        seen.add(key)
        lengths.append(len(text))
        if "english_text" in row:
            english_lengths.append(len(row["english_text"]))
        if "text" in row:
            vocabulary.update(re.findall(r"\w+", normalized))
    return {
        "valid_records": valid,
        "invalid_records": invalid,
        "columns": sorted(columns),
        "missing": dict(missing),
        "intents": dict(intents),
        "slots": dict(slots),
        "languages": dict(languages),
        "splits": dict(splits),
        "duplicate_texts": duplicates,
        "character_lengths": {"min": min(lengths), "median": median(lengths), "max": max(lengths)}
        if lengths
        else None,
        "vocabulary_size": len(vocabulary) if vocabulary else None,
        "english_character_lengths": {
            "min": min(english_lengths),
            "median": median(english_lengths),
            "max": max(english_lengths),
        }
        if english_lengths
        else None,
    }


def massive_rows(path):
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            try:
                row = json.loads(line)
                fields = ("id", "locale", "partition", "intent", "scenario", "utt", "annot_utt")
                if (
                    not isinstance(row, dict)
                    or any(not isinstance(row.get(key), str) for key in fields)
                    or row["locale"] != path.stem
                    or row["partition"] not in {"train", "dev", "test"}
                ):
                    yield None
                else:
                    yield row
            except (ValueError, TypeError):
                yield None


def tabular_rows(path):
    if path.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook

        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            for sheet in workbook:
                yield from sheet.values
        finally:
            workbook.close()
    else:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            yield from csv.reader(stream, delimiter="\t" if path.suffix == ".tsv" else ",")


def parallel_rows(path):
    """Use the observed v4 workbook layouts, retaining source row numbers."""
    rows = iter(tabular_rows(path))
    song_sheet = path.parent.name == "Songs"
    source, target = (4, 5) if song_sheet else (0, 1)
    for number, row in enumerate(rows, 1):
        if not any(row):
            continue
        ar = str(row[source] or "").strip() if source < len(row) else ""
        en = str(row[target] or "").strip() if target < len(row) else ""
        if number == 1 and (
            song_sheet or ("egyptian" in ar.casefold() and "english" in en.casefold())
        ):
            continue
        if not ar or not en:
            yield None
        else:
            yield {"arabic_text": ar, "english_text": en, "locale": "arz-en", "row": number}


def nilechat_rows(path):
    import pyarrow.parquet as pq

    for batch in pq.ParquetFile(path).iter_batches(batch_size=2048, columns=["id", "text"]):
        for row in batch.to_pylist():
            if not isinstance(row["text"], str) or not row["text"].strip():
                yield None
            else:
                yield {
                    **row,
                    "locale": "arz-Arab-detected" if ARABIC.search(row["text"]) else "arz-Latn",
                    "partition": "train",
                }


def speech_inventory(path):
    rates = Counter()
    durations = 0
    invalid = 0
    audio = list(path.rglob("*.wav"))
    for filename in audio:
        try:
            with wave.open(str(filename)) as stream:
                rate = stream.getframerate()
                rates[rate] += 1
                durations += stream.getnframes() / rate
        except (wave.Error, EOFError):
            invalid += 1
    return {
        "audio_files": len(audio),
        "invalid_audio_files": invalid,
        "audio_duration_seconds": round(durations, 3) if audio else None,
        "audio_sample_rates": dict(rates),
        "speakers": None,
    }


def inspect():
    registry_path = MANIFESTS / "dataset_registry.json"
    entries = read(registry_path, [])
    output = []
    for entry in entries:
        key = entry["key"]
        base = ROOT / entry["local_path"]
        files = [
            path
            for path in base.rglob("*")
            if path.is_file() and not path.name.startswith(".") and path.suffix != ".part"
        ]
        row = {
            "id": entry["id"],
            "key": key,
            "files": len(files),
            "status": "NOT INSPECTED",
            "valid_records": None,
            "invalid_records": None,
        }
        output.append(row)
        if entry["download_status"] not in {"DOWNLOADED", "PARTIALLY DOWNLOADED"}:
            if key in {"arzen", "zaebuc"}:
                row.update(speech_inventory(base))
            continue
        if key == "massive":
            paths = sorted(path for path in files if path.name in {"ar-SA.jsonl", "en-US.jsonl"})
            reader = massive_rows
        elif key == "arzen_multigenre":
            paths = sorted(
                path
                for path in files
                if path.suffix.lower() in {".xlsx", ".tsv", ".csv"}
                and not path.name.startswith("~")
            )
            reader = parallel_rows
        elif key == "nilechat":
            paths = sorted(path for path in files if path.suffix == ".parquet")
            reader = nilechat_rows
        else:
            continue
        inspected = {}
        aligned = []
        errors = {}
        for path in paths:
            local = path.relative_to(base).as_posix()
            try:
                if key == "arzen_multigenre":
                    pairs = list(reader(path))
                    aligned.extend(
                        {
                            "dataset_id": entry["id"],
                            "release": entry["revision"],
                            "source_file": local,
                            "row": pair["row"],
                            "arabic_text": pair["arabic_text"],
                            "english_text": pair["english_text"],
                            "split": None,
                        }
                        for pair in pairs
                        if pair is not None
                    )
                    inspected[local] = aggregate(pairs)
                else:
                    inspected[local] = aggregate(reader(path))
                inspected[local]["bytes"] = path.stat().st_size
            except (ValueError, OSError) as error:
                errors[local] = str(error)
        if key == "arzen_multigenre" and aligned:
            output_path = ROOT / "data/processed/arzen_multigenre_parallel.json"
            write(output_path, aligned)
            row["aligned_manifest"] = output_path.relative_to(ROOT).as_posix()
            row["unique_exact_pairs"] = len(
                {(item["arabic_text"], item["english_text"]) for item in aligned}
            )
            row["record_count_note"] = (
                "All published files, including alternative subtitle alignments. File-row count is not an independent-example count."
            )
        row["per_file"] = inspected
        row["errors"] = errors
        complete = bool(inspected) and not errors and (key != "massive" or len(paths) == 2)
        if inspected:
            row["valid_records"] = sum(item["valid_records"] for item in inspected.values())
            row["invalid_records"] = sum(item["invalid_records"] for item in inspected.values())
        row["status"] = (
            ("INSPECTED WITH FLAGS" if row["invalid_records"] else "INSPECTED")
            if complete
            else "REVIEW REQUIRED"
        )
        if complete and entry["download_status"] == "PARTIALLY DOWNLOADED":
            row["record_count_note"] = "Counts cover the locally verified shards only."
        if complete:
            splits = Counter()
            for item in inspected.values():
                splits.update(item["splits"])
            entry.update(actual_record_count=row["valid_records"], splits=dict(splits) or None)
        if key == "massive":
            write(RESULTS / "massive_statistics.json", row)
        print(f"{entry['id']} {row['status']} {row['valid_records']} records")
    write(MANIFESTS / "dataset_statistics.json", output)
    write(registry_path, entries)
    return output


if __name__ == "__main__":
    inspect()
