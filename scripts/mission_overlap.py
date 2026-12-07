"""Review coarse cross-partition matches with aligned waveform correlation."""

import io
import tarfile
from contextlib import ExitStack, closing
from itertools import combinations

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf
from scipy.signal import correlate, correlation_lags

from ml.preprocessing.audio.quality import convert
from scripts.acquisition import safe_path
from scripts.common import ROOT


def waveform_score(first, second, max_lag):
    if not len(first) or not len(second):
        return 0.0
    left = first.astype("float64") - first.mean()
    right = second.astype("float64") - second.mean()
    norm = np.linalg.norm(left) * np.linalg.norm(right)
    if norm == 0:
        return 0.0
    similarity = correlate(left, right, mode="full", method="fft") / norm
    lags = correlation_lags(len(left), len(right), mode="full")
    return min(1.0, float(np.max(np.abs(similarity[np.abs(lags) <= max_lag]))))


def waveform(row, opened, stack):
    path = safe_path(ROOT, row["audio_path"])
    locator = row.get("source_locator") or {}
    if "member" in locator:
        if path not in opened:
            opened[path] = stack.enter_context(tarfile.open(path, mode="r:*"))  # noqa: SIM115
        with (
            closing(opened[path].extractfile(locator["member"])) as member,
            sf.SoundFile(member) as audio,
        ):
            rate = audio.samplerate
            start = round(locator["start_seconds"] * rate)
            end = round(locator["end_seconds"] * rate)
            audio.seek(start)
            values = audio.read(end - start, dtype="float32", always_2d=True)
    elif "parquet_row" in locator:
        if path not in opened:
            opened[path] = pq.ParquetFile(path)
            stack.callback(opened[path].close)
        offset = locator["parquet_row"]
        for batch in opened[path].iter_batches(columns=["audio"], batch_size=8):
            if offset < len(batch):
                sample = batch.column(0)[offset].as_py()
                values, rate = sf.read(io.BytesIO(sample["bytes"]), dtype="float32", always_2d=True)
                break
            offset -= len(batch)
        else:
            raise ValueError("Parquet audio locator is outside the source file")
    else:
        values, rate = sf.read(path, dtype="float32", always_2d=True)
    return convert(values.mean(axis=1), rate, 8000)


def compare(groups, rows):
    keys = {
        tuple(sorted((left["sample_id"], right["sample_id"])))
        for group in groups
        for left, right in combinations(group, 2)
        if (left["split"] == "train" and right["split"] in ("test", "validation"))
        or (right["split"] == "train" and left["split"] in ("test", "validation"))
    }
    compared = []
    opened = {}
    with ExitStack() as stack:
        for left, right in sorted(keys):
            try:
                score = waveform_score(
                    waveform(rows[left], opened, stack), waveform(rows[right], opened, stack), 1600
                )
            except (OSError, ValueError, RuntimeError, KeyError) as error:
                compared.append({"sample_ids": [left, right], "error": type(error).__name__})
                continue
            compared.append(
                {
                    "sample_ids": [left, right],
                    "score": round(score, 6),
                    "strong_match": score >= 0.85,
                }
            )
    return {
        "method": "Maximum absolute waveform correlation at 8 kHz with ±200 ms alignment",
        "match_threshold": 0.85,
        "candidate_pairs": len(keys),
        "comparisons": compared,
        "strong_matches": sum(item.get("strong_match", False) for item in compared),
        "read_errors": sum("error" in item for item in compared),
    }
