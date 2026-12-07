"""Read original Egyptian evaluation packages and measure local Whisper baselines."""

import hashlib
import io
import json
import re
import subprocess
import tarfile
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep

import numpy as np
import psutil
import pyarrow.parquet as pq
import soundfile as sf

from ml.preprocessing.audio.quality import canonical_hash, coarse_fingerprint, convert
from ml.preprocessing.text.egyptian import detected_script, normalize
from scripts.common import CACHE, ROOT, config, read, write
from scripts.mission_download import RAW, pairs
from scripts.mission_preprocess import MANIFESTS, json_lines, manifest_row, write_manifest
from scripts.mission_sources import REPORTS


def segment_bounds(segment, rate):
    start = float(segment["begin_time"])
    end = float(segment["end_time"])
    return start, end, round(start * rate), round(end * rate)


def audio_rows(entry):
    folder = RAW / entry["key"] / entry["revision"] / entry["prefix"]
    if entry["key"] == "casablanca":
        for path in sorted(folder.glob("*.parquet")):
            split = path.name.split("-", 1)[0]
            offset = 0
            for batch in pq.ParquetFile(path).iter_batches(batch_size=12):
                for item in batch.to_pylist():
                    buffer = item["audio"]["bytes"]
                    if buffer is None:
                        raise ValueError(
                            "Expected self-contained audio bytes in Casablanca parquet"
                        )
                    audio, rate = sf.read(io.BytesIO(buffer), dtype="float32", always_2d=True)
                    source = str(item["seg_id"])
                    row = evaluation_row(
                        entry,
                        path,
                        source,
                        item["transcription"],
                        audio,
                        rate,
                        split,
                        gender=item["gender"],
                        source_locator={"parquet_row": offset},
                    )
                    offset += 1
                    yield row, audio, rate
    else:
        for path in sorted(folder.glob("*.tar")):
            with tarfile.open(path, mode="r|*") as archive:
                for name, raw_wav, raw_json in pairs(archive):
                    payload = json.loads(raw_json)
                    with sf.SoundFile(io.BytesIO(raw_wav)) as audio:
                        rate = audio.samplerate
                        for segment in payload["segments"]:
                            start_seconds, end_seconds, start, end = segment_bounds(segment, rate)
                            if not 0 <= start < end <= len(audio):
                                continue
                            audio.seek(start)
                            samples = audio.read(end - start, dtype="float32", always_2d=True)
                            speaker = segment.get("speaker")
                            row = evaluation_row(
                                entry,
                                path,
                                str(segment["sid"]),
                                segment["text"],
                                samples,
                                rate,
                                "test",
                                gender=segment.get("gender"),
                                speaker_id=str(speaker) if speaker is not None else None,
                                session_id=payload.get("aid"),
                                source_locator={
                                    "member": f"{name}.wav",
                                    "start_seconds": start_seconds,
                                    "end_seconds": end_seconds,
                                },
                            )
                            yield row, samples, rate


def evaluation_row(entry, path, source, text, audio, rate, split, **metadata):
    samples = convert(audio.mean(axis=1), rate)
    return manifest_row(
        entry,
        source,
        transcript=text,
        audio_path=path.relative_to(ROOT).as_posix(),
        split=split,
        dialect="eg",
        language="ar",
        sampling_rate=rate,
        duration_seconds=len(audio) / rate,
        transcript_quality="human_reference",
        is_synthetic=False,
        audio_hash=canonical_hash(samples),
        near_fingerprint=coarse_fingerprint(samples),
        quality_state="evaluation",
        **metadata,
    )


def index_all(dataset=None, resume=False):
    entries = config("dataset_mission")["datasets"]
    outputs = read(REPORTS / "evaluation_manifest_metrics.json", {}) if resume or dataset else {}
    for entry in entries:
        key = entry["key"]
        if key not in {"casablanca", "gigaspeechbench"} or dataset not in (None, key):
            continue
        report = read(REPORTS / "download_standard.json", {}).get(key, {})
        if report.get("status") != "EVALUATION_ONLY":
            continue
        if resume and key in outputs and (MANIFESTS / f"{key}.jsonl").is_file():
            continue
        outputs[key] = write_manifest(key, (row for row, _, _ in audio_rows(entry)))
    if outputs:
        outputs["asr_evaluation"] = write_manifest(
            "asr_evaluation",
            (
                row
                for key in ("casablanca", "gigaspeechbench")
                if key in outputs
                for row in json_lines(MANIFESTS / f"{key}.jsonl")
            ),
        )
    write(REPORTS / "evaluation_manifest_metrics.json", outputs)
    return outputs


def spoken_reference(text):
    """Remove Casablanca's square-bracketed non-speech events for scoring."""
    return normalize(re.sub(r"\[[^\[\]\n]+\]", " ", text or ""), "asr_eval")


def evaluate(sample_count=24, seed=42, dataset="casablanca", backend="native"):
    from jiwer import process_characters, process_words

    acquired = read(REPORTS / "download_standard.json", {}).get(dataset, {})
    if acquired.get("status") != "EVALUATION_ONLY":
        raise ValueError("Complete and verify the selected evaluation package first")
    if backend == "native":
        executable = CACHE / "smoke/whisper-cpp/Release/whisper-cli.exe"
        if not executable.is_file():
            raise ValueError("Build the pinned whisper.cpp runner with scripts.setup_native_smoke")
    else:
        import torch
        from transformers import WhisperForConditionalGeneration, WhisperProcessor

        torch.set_num_threads(min(4, torch.get_num_threads()))
    entry = next(row for row in config("dataset_mission")["datasets"] if row["key"] == dataset)
    strata = defaultdict(list)
    for row, audio, rate in audio_rows(entry):
        reference = (
            spoken_reference(row["text_original"])
            if dataset == "casablanca"
            else normalize(row["text_original"] or "", "asr_eval")
        )
        if row["split"] != "test" or not reference or not 0.5 <= row["duration_seconds"] <= 29.5:
            continue
        row["scoring_reference"] = reference
        script = detected_script(reference)
        if script not in {"arabic_latin", "arabic", "latin"}:
            continue
        ranking = hashlib.sha256(f"{seed}:{row['sample_id']}".encode()).hexdigest()
        targets = strata[script]
        if len(targets) < sample_count or ranking < targets[-1][0]:
            targets.append(
                (ranking, row, convert(audio.mean(axis=1), rate).astype("float32") / 32768)
            )
            targets.sort(key=lambda item: item[0])
            del targets[sample_count:]
    if not strata:
        raise ValueError("No non-empty Egyptian evaluation clips met the duration bounds")
    selected = []
    while len(selected) < sample_count and any(strata.values()):
        for script, options in sorted(strata.items()):
            if options and len(selected) < sample_count:
                _, row, audio = options.pop(0)
                selected.append((script, row, audio))
    results = {}
    process = psutil.Process()
    for name in ("whisper-tiny", "whisper-base"):
        if backend == "native":
            weights = (
                ROOT / "models/quantized/asr" / f"ggml-{name.removeprefix('whisper-')}-q5_1.bin"
            )
        else:
            path = ROOT / "models/pretrained/asr" / name
            weights = path / "model.safetensors"
            processor = WhisperProcessor.from_pretrained(path, local_files_only=True)
            model = WhisperForConditionalGeneration.from_pretrained(
                path, local_files_only=True
            ).eval()
        references = defaultdict(list)
        predictions = defaultdict(list)
        elapsed = []
        peak_observed = 0
        for script, row, pcm in selected:
            started = perf_counter()
            if backend == "native":
                with TemporaryDirectory(dir=CACHE) as directory:
                    audio_path = Path(directory) / "input.wav"
                    output_path = Path(directory) / "transcript"
                    sf.write(audio_path, pcm, 16000, subtype="PCM_16")
                    command = [
                        str(executable),
                        "-m",
                        str(weights),
                        "-f",
                        str(audio_path),
                        "-t",
                        "4",
                        "-ng",
                        "-l",
                        "ar",
                        "-otxt",
                        "-of",
                        str(output_path),
                    ]
                    with (
                        (Path(directory) / "stderr.txt").open("w+b") as stderr,
                        subprocess.Popen(
                            command, stdout=subprocess.DEVNULL, stderr=stderr
                        ) as child,
                    ):
                        until = perf_counter() + 90
                        while child.poll() is None:
                            if perf_counter() >= until:
                                child.kill()
                                raise TimeoutError("whisper.cpp exceeded 90 seconds for one clip")
                            try:
                                peak_observed = max(
                                    peak_observed, psutil.Process(child.pid).memory_info().rss
                                )
                            except psutil.NoSuchProcess:
                                break
                            sleep(0.05)
                        if child.wait():
                            raise RuntimeError(f"whisper.cpp failed ({child.returncode})")
                    transcript = output_path.with_suffix(".txt").read_text(encoding="utf-8")
            else:
                inputs = processor(
                    pcm, sampling_rate=16000, return_tensors="pt", return_attention_mask=True
                )
                with torch.inference_mode():
                    output = model.generate(
                        inputs.input_features,
                        attention_mask=inputs.attention_mask,
                        language="arabic",
                        task="transcribe",
                        max_new_tokens=160,
                    )
                transcript = processor.batch_decode(output, skip_special_tokens=True)[0]
                peak_observed = max(peak_observed, process.memory_info().rss)
            elapsed.append(perf_counter() - started)
            for group in ("all", script):
                references[group].append(row["scoring_reference"])
                predictions[group].append(normalize(transcript, "asr_eval"))
        groups = {
            group: {
                "clips": len(references[group]),
                "wer": process_words(references[group], predictions[group]).wer,
                "cer": process_characters(references[group], predictions[group]).cer,
            }
            for group in references
        }
        results[name] = {
            "metrics": groups,
            "median_seconds": float(np.median(elapsed)),
            "p95_seconds": float(np.percentile(elapsed, 95)),
            "realtime_factor": sum(elapsed)
            / sum(row["duration_seconds"] for _, row, _ in selected),
            "max_observed_rss_bytes": peak_observed,
            "weights_bytes": weights.stat().st_size,
        }
        print(f"{name}: {groups['all']}", flush=True)
        if backend != "native":
            del model
    summary = {
        "dataset": dataset,
        "revision": entry["revision"],
        "split": "test",
        "seed": seed,
        "hardware": "desktop CPU",
        "backend": "whisper.cpp Q5_1, cold start per clip"
        if backend == "native"
        else "PyTorch CPU",
        "selection": (
            "Stable hash by spoken reference script. "
            + ("Bracketed non-speech events are excluded. " if dataset == "casablanca" else "")
            + "Arabic language prompt fixed for all Egyptian clips."
        ),
        "sample_ids": [row["sample_id"] for _, row, _ in selected],
        "models": results,
    }
    write(REPORTS / f"asr_metrics_{dataset}.json", summary)
    return summary
