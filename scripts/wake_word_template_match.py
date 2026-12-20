"""Match FEKRY wake-word candidates to recorded positive templates."""

import numpy as np
import soundfile as sf

from scripts.acquisition import safe_path, sha256
from scripts.common import write
from scripts.wake_word_pilot_train import PILOT, RATE, features, metrics, split_rows


def trim_edges(samples):
    peak = np.max(np.abs(samples))
    if peak <= 1e-6:
        return samples
    # Sample-level gate locates speech edges. Padding retains the onset and offset.
    active = np.flatnonzero(np.abs(samples) >= max(0.004, 0.07 * peak))
    if not len(active):
        return samples
    padding = RATE // 12
    return samples[max(0, active[0] - padding) : active[-1] + padding + 1]


def unit_features(samples):
    vector = features(trim_edges(samples))
    return vector / max(float(np.linalg.norm(vector)), 1e-10)


def similarity(samples, templates):
    scores = templates @ unit_features(samples)
    return float(np.sort(scores)[-3:].mean())


def load_audio(root, row):
    path = safe_path(root, row["audio_path"])
    if sha256(path) != row["audio_sha256"]:
        raise ValueError(f"Stale audio manifest: {row['recording_id']}")
    samples, rate = sf.read(path, dtype="float64")
    if rate != RATE or samples.ndim != 1 or not len(samples):
        raise ValueError(f"Invalid WAV: {row['recording_id']}")
    return samples


def calibrate(root=PILOT, *, tuned_floor=None):
    train = split_rows(root, "train")
    validation = split_rows(root, "validation")
    if {row["pcm_sha256"] for row in train} & {row["pcm_sha256"] for row in validation}:
        raise ValueError("Template and calibration audio overlap")
    positives = [row for row in train if row["wake_word_label"] == 1]
    templates = np.stack([unit_features(load_audio(root, row)) for row in positives])
    labels = [row["wake_word_label"] for row in validation]
    scores = np.array([similarity(load_audio(root, row), templates) for row in validation])
    candidates = [(float(t), metrics(labels, scores >= t)) for t in np.unique(scores)]
    threshold, results = min(
        ((t, m) for t, m in candidates if m["recall"] >= 0.70),
        key=lambda pair: (pair[1]["fp"], -pair[1]["recall"], -pair[0]),
    )
    report = {
        "method": "Mean top-three cosine similarity of fixed temporal MFCC features",
        "template_speaker": "Speaker_001",
        "template_count": len(positives),
        "calibration_speaker": "Speaker_002",
        "calibration_clips": len(validation),
        "criterion": "Fewest false positives at positive recall of at least 70%",
        "threshold": threshold,
        "validation": results,
        "training": False,
    }
    write(root / "reports/wake_word_template_calibration.json", report)
    if tuned_floor is not None:
        updated, after = min(
            ((t, m) for t, m in candidates if t >= threshold and m["recall"] >= tuned_floor),
            key=lambda pair: (pair[1]["fp"], -pair[1]["recall"], -pair[0]),
        )
        report["comparison"] = {
            "minimum_recall": tuned_floor,
            "before": {"threshold": threshold, **results},
            "after": {"threshold": updated, **after},
        }
        write(root / "reports/wake_word_template_threshold_comparison.json", report)
    return templates, threshold, report
