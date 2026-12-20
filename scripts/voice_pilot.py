"""Process the private FEKRY voice pilot and run CPU-only inference."""

import argparse
import csv
import hashlib
import html
import json
import re
import subprocess
import wave
from collections import Counter
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
from openpyxl import Workbook, load_workbook

from ml.preprocessing.audio.quality import canonical_hash, inspect
from ml.preprocessing.text.egyptian import normalize
from scripts.common import CACHE, ROOT, config, read, write

PILOT = ROOT / "datasets/voice_pilot"
CATEGORIES = {
    "ASR": ("ASR", 60, None),
    "Wake_Word_Positive": ("WAKE_POS", 50, 1),
    "Wake_Word_Negative": ("WAKE_NEG", 100, 0),
}


def route_prediction(model, threshold, text):
    from ml.decision_models.text_baseline import route

    started = perf_counter()
    normalized = normalize(text, "nlu")
    probabilities = model.predict_proba([normalized])[0]
    index = int(np.argmax(probabilities))
    result = route(text, str(model.classes_[index]), float(probabilities[index]), threshold)
    return {**result, "normalized_text": normalized, "seconds": perf_counter() - started}


def natural(path):
    return tuple(
        int(part) if part.isdecimal() else part.casefold()
        for part in re.split(r"(\d+)", path.as_posix())
    )


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def wav_pcm(path):
    with wave.open(str(path), "rb") as source:
        if (source.getframerate(), source.getnchannels(), source.getsampwidth()) != (16000, 1, 2):
            raise ValueError("Expected 16 kHz mono PCM16")
        pcm = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2")
        if len(pcm) != source.getnframes() or not len(pcm):
            raise ValueError("Empty or truncated WAV")
        return pcm


def convert(source, target, ffmpeg, ffprobe):
    probe = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_streams",
            "-of",
            "json",
            str(source),
        ],
        check=True,
        capture_output=True,
        timeout=60,
    )
    streams = json.loads(probe.stdout)["streams"]
    if not streams:
        raise ValueError("No audio stream")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        wav = Path(tmp) / "clip.wav"
        subprocess.run(
            [
                ffmpeg,
                "-nostdin",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(source),
                "-map",
                "0:a:0",
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-c:a",
                "pcm_s16le",
                str(wav),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        pcm = wav_pcm(wav)
        wav.replace(target)
    return streams[0], pcm


def gather(root, speaker, ffmpeg, ffprobe):
    settings = config("training")["audio"]
    checkpoint = root / "metadata/metadata.jsonl"
    previous = (
        {
            item["original_path"]: item
            for line in checkpoint.read_text(encoding="utf-8").splitlines()
            if (item := json.loads(line))["speaker_id"] == speaker
        }
        if checkpoint.is_file()
        else {}
    )
    rows = []
    original_hashes = {}
    audio_hashes = {}
    for category, (tag, _, label) in CATEGORIES.items():
        folder = root / speaker / category
        sources = (p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() == ".mp4")
        for number, source in enumerate(sorted(sources, key=natural), 1):
            key = f"SPK{speaker.rsplit('_', 1)[1]}_{tag}_{number:03d}"
            target = root / "processed" / speaker / category / f"{key}.wav"
            digest = file_hash(source)
            duplicate = original_hashes.setdefault(digest, key)
            row = {
                "recording_id": key,
                "speaker_id": speaker,
                "original_filename": source.name,
                "original_path": source.relative_to(root).as_posix(),
                "processed_filename": None,
                "original_format": "mp4",
                "processed_format": None,
                "recording_type": category,
                "sequence_number": number,
                "original_bytes": source.stat().st_size,
                "expected_transcript": None,
                "actual_transcript": None,
                "predicted_transcript": None,
                "transcript_review_status": "UNVERIFIED",
                "language": None,
                "wake_word_label": label,
                "label_review_status": "UNVERIFIED" if label is not None else None,
                "intent": None,
                "duration_seconds": None,
                "original_sample_rate": None,
                "original_channels": None,
                "original_codec": None,
                "processed_sample_rate": None,
                "channels": None,
                "bit_depth": None,
                "clipping_ratio": None,
                "silence_ratio": None,
                "rms_dbfs": None,
                "peak_dbfs": None,
                "file_hash": digest,
                "processed_hash": None,
                "quality_status": "REJECTED",
                "review_status": "PENDING",
                "processed_path": None,
                "mapping_confidence": "filename_order_only",
                "duplicate_of": None,
                "issues": [],
                "predictions": {},
                "routing": {},
            }
            try:
                saved = previous.get(row["original_path"], {})
                if (
                    saved.get("file_hash") == digest
                    and target.is_file()
                    and saved.get("processed_hash") == file_hash(target)
                ):
                    pcm = wav_pcm(target)
                    stream = {
                        "sample_rate": saved["original_sample_rate"],
                        "channels": saved["original_channels"],
                        "codec_name": saved["original_codec"],
                    }
                else:
                    stream, pcm = convert(source, target, ffmpeg, ffprobe)
                samples = pcm.astype(np.float64) / 32768
                _, quality = inspect(samples[:, None], 16000, settings)
                repeated = audio_hashes.setdefault(canonical_hash(pcm), key)
                duplicate = duplicate if duplicate != key else repeated
                flags = quality["quality_flags"]
                silence = 1 - quality["active_ratio"]
                if silence > 0.8:
                    flags.append("excessive_silence")
                if duplicate != key:
                    flags.append("exact_duplicate")
                row.update(
                    processed_filename=target.name,
                    processed_format="wav",
                    duration_seconds=len(pcm) / 16000,
                    original_sample_rate=int(stream["sample_rate"]),
                    original_channels=stream.get("channels"),
                    original_codec=stream.get("codec_name"),
                    processed_sample_rate=16000,
                    channels=1,
                    bit_depth=16,
                    clipping_ratio=quality["clipping_ratio"],
                    silence_ratio=silence,
                    rms_dbfs=quality["rms_dbfs"],
                    peak_dbfs=float(20 * np.log10(max(np.abs(samples).max(), 1e-9))),
                    processed_path=target.relative_to(root).as_posix(),
                    processed_hash=file_hash(target),
                    quality_status="NEEDS_REVIEW" if flags else "ACCEPTED",
                    duplicate_of=duplicate if duplicate != key else None,
                    issues=flags,
                )
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                row["issues"].append(str(error))
                if duplicate != key:
                    row["duplicate_of"] = duplicate
            rows.append(row)
    return rows


def infer(root, rows):
    import joblib

    runner = CACHE / "smoke/whisper-cpp/Release/whisper-cli.exe"
    baseline = CACHE / "dataset-mission/decision-baseline.joblib"
    classifier = joblib.load(baseline) if baseline.is_file() else None
    models = {
        name: ROOT / f"models/quantized/asr/ggml-{name}-q5_1.bin" for name in ("tiny", "base")
    }
    fingerprints = {
        name: [file_hash(model), file_hash(runner)]
        for name, model in models.items()
        if runner.is_file() and model.is_file()
    }
    for row in rows:
        if row["recording_type"] != "ASR" or not row["processed_path"]:
            continue
        audio = root / row["processed_path"]
        for name, model_fingerprint in fingerprints.items():
            model = models[name]
            checkpoint = root / "experiments" / f"{row['recording_id']}-{name}.json"
            fingerprint = [row["processed_hash"], *model_fingerprint]
            result = read(checkpoint, {})
            if result.get("fingerprint") != fingerprint or "error" in result:
                started = perf_counter()
                with TemporaryDirectory(dir=root / "experiments") as temp:
                    output = Path(temp) / "prediction"
                    try:
                        subprocess.run(
                            [
                                str(runner),
                                "-m",
                                str(model),
                                "-f",
                                str(audio),
                                "-ng",
                                "-t",
                                "4",
                                "-l",
                                "auto",
                                "-otxt",
                                "-of",
                                str(output),
                            ],
                            check=True,
                            capture_output=True,
                            timeout=120,
                        )
                        prediction = output.with_suffix(".txt").read_text(encoding="utf-8").strip()
                        result = {
                            "text": prediction,
                            "seconds": perf_counter() - started,
                            "fingerprint": fingerprint,
                        }
                    except (OSError, subprocess.SubprocessError) as error:
                        result = {"error": str(error), "fingerprint": fingerprint}
                write(checkpoint, result)
            row["predictions"][name] = {
                key: value for key, value in result.items() if key != "fingerprint"
            }
        row["predicted_transcript"] = row["predictions"].get("base", {}).get("text") or row[
            "predictions"
        ].get("tiny", {}).get("text")
        if classifier is not None and row["predicted_transcript"]:
            row["routing"] = route_prediction(
                classifier["model"],
                classifier["threshold"],
                row["predicted_transcript"],
            )


def export(root, speaker, rows, references=None):
    meta = root / "metadata"
    reports = root / "reports"
    columns = list(rows[0]) if rows else ["recording_id"]
    existing = root / "FEKRY_Voice_Metadata.xlsx"
    destination = meta / existing.name
    workbook = (
        load_workbook(destination if destination.exists() else existing)
        if (destination.exists() or existing.exists())
        else Workbook()
    )
    sheet = workbook[speaker] if speaker in workbook.sheetnames else workbook.create_sheet(speaker)
    if "Sheet" in workbook.sheetnames and workbook["Sheet"]["A1"].value is None:
        del workbook["Sheet"]
    header = [cell.value for cell in sheet[1]]
    by_source = {
        (old.get("original_path") or old.get("original_filename"), old.get("file_hash")): old
        for values in sheet.iter_rows(min_row=2, values_only=True)
        if (old := dict(zip(header, values))).get("recording_id")
    }
    sheet.delete_rows(1, sheet.max_row)
    sheet.append(columns)
    editable = (
        "expected_transcript",
        "actual_transcript",
        "transcript_review_status",
        "language",
        "intent",
        "label_review_status",
        "review_status",
    )
    for row in rows:
        previous = by_source.get((row["original_path"], row["file_hash"]), {})
        for key in editable:
            if previous.get(key) is not None:
                row[key] = previous[key]
        if references and row["recording_id"] in references:
            row["actual_transcript"] = references[row["recording_id"]]
            row["transcript_review_status"] = "VERIFIED"
        sheet.append(
            [
                json.dumps(row[key], ensure_ascii=False)
                if isinstance(row[key], (dict, list))
                else row[key]
                for key in columns
            ]
        )
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"
        if row["processed_path"]:
            sheet.cell(sheet.max_row, 1).hyperlink = "../" + row["processed_path"]
    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = sheet.dimensions
    for name in ("A", "C", "D", "E", "K", "L", "M"):
        sheet.column_dimensions[name].width = 29
    with TemporaryDirectory(dir=meta) as tmp:
        temporary = Path(tmp) / existing.name
        workbook.save(temporary)
        temporary.replace(destination)
    for name, selection, fields in (
        ("metadata", rows, columns),
        ("asr_metadata", [row for row in rows if row["recording_type"] == "ASR"], columns),
        (
            "wake_word_metadata",
            [row for row in rows if row["wake_word_label"] is not None],
            columns,
        ),
        (
            "renaming_manifest",
            rows,
            [
                "recording_id",
                "original_path",
                "processed_path",
                "sequence_number",
                "mapping_confidence",
                "file_hash",
                "processed_hash",
            ],
        ),
        (
            "manual_review_queue",
            [row for row in rows if row["review_status"] == "PENDING"],
            columns,
        ),
    ):
        with (meta / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=fields)
            writer.writeheader()
            for row in selection:
                writer.writerow(
                    {
                        key: json.dumps(row[key], ensure_ascii=False)
                        if isinstance(row[key], (list, dict))
                        else row[key]
                        for key in fields
                    }
                )
    (meta / "metadata.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )
    counts = Counter(row["recording_type"] for row in rows)
    valid = [row for row in rows if row["processed_path"]]
    review = [
        row
        for row in rows
        if row["recording_type"] == "ASR"
        and row["actual_transcript"]
        and row["transcript_review_status"] == "VERIFIED"
    ]
    asr = {}
    for name in ("tiny", "base"):
        model_rows = [row for row in valid if "seconds" in row["predictions"].get(name, {})]
        times = [row["predictions"][name]["seconds"] for row in model_rows]
        scored = [row for row in review if row in model_rows]
        scores = {"wer": None, "cer": None}
        if scored:
            import jiwer

            references = [normalize(row["actual_transcript"], "asr_eval") for row in scored]
            predictions = [
                normalize(row["predictions"][name]["text"], "asr_eval") for row in scored
            ]
            scores = {
                "wer": jiwer.wer(references, predictions),
                "cer": jiwer.cer(references, predictions),
            }
        asr[name] = dict(
            predictions=len(times),
            median_seconds=median(times) if times else None,
            p95_seconds=float(np.percentile(times, 95)) if times else None,
            realtime_factor=sum(times) / sum(row["duration_seconds"] for row in model_rows)
            if times
            else None,
            scored=len(scored),
            **scores,
        )
    routes = [row["routing"] for row in rows if row["routing"]]
    planned = sum(category[1] for category in CATEGORIES.values())
    metrics = {
        "original_mp4": len(rows),
        "converted_wav": len(valid),
        "failed": len(rows) - len(valid),
        "renamed": len(valid),
        "counts": dict(counts),
        "missing": sum(max(0, target - counts[key]) for key, (_, target, _) in CATEGORIES.items()),
        "completion_pct": 100 * len(valid) / planned,
        "metadata_rows": len(rows),
        "audio_seconds": sum(row["duration_seconds"] for row in valid),
        "duplicates": sum(row["duplicate_of"] is not None for row in rows),
        "quality": dict(Counter(row["quality_status"] for row in rows)),
        "manual_review": sum(row["review_status"] == "PENDING" for row in rows),
        "verified_transcripts": len(review),
        "asr": asr,
        "wake_word_metrics": None,
        "decisions": len(routes),
        "decision_accuracy": None,
        "routing_median_ms": 1000 * median(row["seconds"] for row in routes) if routes else None,
        "training": None,
        "inference_device": "CPU",
    }
    write(reports / "metrics.json", metrics)
    summaries = {
        "conversion": f"{len(rows)} original MP4 files, {len(valid)} verified WAV files and {metrics['failed']} failures. IDs use natural filename order. Prompt order requires confirmation.",
        "audio_quality": f"{metrics['quality']}. Exact duplicate rows: {metrics['duplicates']}. Silence is the fraction of 20 ms frames below the configured activity threshold.",
        "asr_evaluation": f"{asr}. Only independently verified transcripts are eligible for scoring.",
        "wake_word_evaluation": "Metrics unavailable. No trained detector was found. Folder labels are provisional pending listening review.",
        "decision_model_evaluation": f"{len(routes)} local dry-run predictions. Accuracy and matched reference comparison are unavailable without reviewed labels.",
        "pilot_experiment": "Single-speaker pilot. Training deferred pending verified references, wake labels, and a defensible session or prompt group holdout.",
    }
    for name, body in summaries.items():
        (reports / f"{name}_report.md").write_text(
            f"# {name.replace('_', ' ').title()}\n\n{body}\n", encoding="utf-8"
        )
    dashboard(root, rows, valid, metrics, summaries)
    return metrics


def dashboard(root, rows, valid, metrics, summaries):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figures = root / "reports/figures"
    figures.mkdir(exist_ok=True)
    for field in ("duration_seconds", "rms_dbfs", "silence_ratio"):
        fig, ax = plt.subplots()
        ax.hist([row[field] for row in valid], bins=20)
        ax.set(xlabel=field.replace("_", " "), ylabel="Recordings")
        fig.savefig(figures / f"{field}.png", dpi=140)
        plt.close(fig)
    for index, subset in enumerate((metrics["quality"], metrics["counts"])):
        fig, ax = plt.subplots()
        ax.barh(list(subset), list(subset.values()))
        fig.tight_layout()
        fig.savefig(figures / f"counts-{index}.png", dpi=140)
        plt.close(fig)
    if valid:
        pcm = wav_pcm(root / valid[0]["processed_path"]).astype(float) / 32768
        fig, axes = plt.subplots(2, 1, constrained_layout=True)
        axes[0].plot(np.arange(len(pcm)) / 16000, pcm, linewidth=0.5)
        axes[0].set(xlabel="Seconds", ylabel="Amplitude")
        from scipy.signal import stft

        frequencies, times, spectrum = stft(pcm, fs=16000, nperseg=min(400, len(pcm)))
        mel = 2595 * np.log10(1 + frequencies / 700)
        edges = np.linspace(0, mel[-1], 42)
        rising = (mel - edges[:-2, None]) / (edges[1:-1, None] - edges[:-2, None])
        falling = (edges[2:, None] - mel) / (edges[2:, None] - edges[1:-1, None])
        weights = np.maximum(0, np.minimum(rising, falling))
        mel_power = weights @ np.abs(spectrum) ** 2
        axes[1].pcolormesh(
            times,
            edges[1:-1],
            10 * np.log10(np.maximum(mel_power, 1e-14)),
            shading="auto",
            cmap="magma",
        )
        axes[1].set(xlabel="Seconds", ylabel="Mel scale")
        fig.savefig(figures / "representative.png", dpi=140)
        plt.close(fig)
    esc = lambda value: html.escape(str(value if value is not None else "Unavailable"))
    cards = "".join(
        f"<article><h2>{esc(key.replace('_', ' '))}</h2><p>{esc(value)}</p></article>"
        for key, value in metrics.items()
    )
    items = []
    for row in rows:
        path = row["processed_path"]
        audio = f'<audio controls preload="none" src="../{esc(path)}"></audio>' if path else ""
        predictions = "".join(
            f"<p><b>{esc(model)}</b> <span dir='auto'>{esc(result.get('text'))}</span></p>"
            for model, result in row["predictions"].items()
        )
        items.append(
            f"<tr><td>{esc(row['recording_id'])}</td><td>{audio}</td><td>{predictions}"
            f"<p>Reference: <span dir='auto'>{esc(row['actual_transcript'])}</span></p>"
            f"<p>{esc(row['transcript_review_status'])}</p></td>"
            f"<td>{esc(row['quality_status'])} · {esc(', '.join(row['issues']))}</td></tr>"
        )
    images = "".join(
        f'<img src="figures/{esc(path.name)}" alt="{esc(path.stem)}">'
        for path in sorted(figures.glob("*.png"))
    )
    notes = "".join(f"<li>{esc(body)}</li>" for body in summaries.values())
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>FEKRY voice pilot</title>
<style>
body{{font:16px system-ui;color:#192637;background:#f3f6fa;margin:2rem auto;padding:0 1rem;max-width:1250px}}
section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem}}
article,details{{padding:1rem;background:white;border-radius:10px;overflow-wrap:anywhere}}
article h2{{font-size:1rem;color:#245787}}table{{width:100%;text-align:left;background:white;border-collapse:collapse}}
td,th{{padding:.65rem;border-bottom:1px solid #dce4ed}}img{{width:100%;background:white}}
input{{font:inherit;padding:.5rem}}.scroll{{overflow:auto}}
</style><main><h1>FEKRY voice pilot</h1><section>{cards}</section>
<h2>Evaluation notes</h2><ul>{notes}</ul><h2>Audio quality</h2><section>{images}</section>
<h2>Recording and transcript review</h2><p>Edit verified references in the local metadata workbook.</p>
<label for="search">Filter recordings</label> <input id="search" type="search">
<div class="scroll"><table><thead><tr><th>ID</th><th>Playback</th><th>Prediction and reference</th><th>Quality</th>
</tr></thead><tbody>{"".join(items)}</tbody></table></div></main>
<script>const q=document.querySelector('#search');q.addEventListener('input',()=>{{
for(const row of document.querySelectorAll('tbody tr')) row.hidden=!row.textContent.toLowerCase().includes(q.value.toLowerCase())
}})</script></html>"""
    (root / "reports/dashboard.html").write_text(page, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PILOT)
    parser.add_argument("--speaker", default="Speaker_001")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--import-references", type=Path)
    args = parser.parse_args()
    for folder in ("metadata", "reports", "experiments", "quarantine"):
        (args.root / folder).mkdir(parents=True, exist_ok=True)
    if args.import_references:
        from scripts.voice_pilot_review import import_references

        metadata = args.root / "metadata/metadata.jsonl"
        rows = [
            row
            for line in metadata.read_text(encoding="utf-8").splitlines()
            if (row := json.loads(line))["speaker_id"] == args.speaker
        ]
        references = import_references(args.import_references, rows)
        if not references:
            raise SystemExit("No verified references in the review file")
        for row in rows:
            if (
                row["recording_id"] in references
                and file_hash(args.root / row["processed_path"]) != row["processed_hash"]
            ):
                raise SystemExit(f"Audio changed: {row['recording_id']}")
        print(json.dumps(export(args.root, args.speaker, rows, references), indent=2))
        return
    rows = gather(args.root, args.speaker, args.ffmpeg, args.ffprobe)
    if not rows:
        raise SystemExit("No MP4 recordings found")
    if not args.prepare_only:
        infer(args.root, rows)
    print(json.dumps(export(args.root, args.speaker, rows), indent=2))


if __name__ == "__main__":
    main()
