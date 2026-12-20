"""Join the three publisher text streams by utterance ID within each split."""

from collections import Counter

from scripts.common import ROOT, write

SOURCE = ROOT / "data/raw/arzen/ArzEn-ST_Translations_1.0/data"
OUTPUT = ROOT / "data/processed/arzen_st"
STREAMS = {
    "transcript": ("transcriptions", "src"),
    "egyptian_arabic": ("translations_EgyptianArabic", "tgtEg"),
    "english": ("translations_English", "tgtEn"),
}


def read_stream(path):
    records = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        utterance_id, separator, text = line.partition("\t")
        if not separator or not utterance_id.strip() or utterance_id in records:
            raise ValueError(f"{path}:{line_number}: missing or duplicate utterance ID")
        records[utterance_id] = text
    return records


def prepare():
    combined = {}
    speakers = set()
    summary = {"dataset": "ArzEn-ST", "release": "1.0", "splits": {}}
    for split in ("train", "dev", "test"):
        streams = {
            field: read_stream(SOURCE / folder / f"{split}.{extension}")
            for field, (folder, extension) in STREAMS.items()
        }
        utterances = streams["transcript"]
        if any(stream.keys() != utterances.keys() for stream in streams.values()):
            raise ValueError(f"{split}: publisher streams contain different utterance IDs")
        split_speakers = {key.split("-", 1)[0] for key in utterances}
        if speakers & split_speakers:
            raise ValueError(f"{split}: speaker appears in multiple publisher splits")
        speakers.update(split_speakers)
        empty_fields = Counter()
        rows = []
        for key in utterances:
            texts = {field: stream[key] for field, stream in streams.items()}
            empty_fields.update(field for field, value in texts.items() if not value.strip())
            rows.append({"utterance_id": key, "split": split, **texts})
        combined[split] = rows
        summary["splits"][split] = {
            "utterances": len(rows),
            "speakers": len(split_speakers),
            "empty_fields": dict(empty_fields),
        }
    for split, rows in combined.items():
        write(OUTPUT / f"{split}.json", rows)
    summary["total_utterances"] = sum(len(rows) for rows in combined.values())
    summary["total_speakers"] = len(speakers)
    write(OUTPUT / "summary.json", summary)
    return summary


if __name__ == "__main__":
    print(prepare())
