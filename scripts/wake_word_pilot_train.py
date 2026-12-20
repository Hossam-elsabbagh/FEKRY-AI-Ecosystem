"""Train and evaluate a speaker-disjoint acoustic FEKRY wake-word pilot."""

import argparse
import json
from time import perf_counter

import joblib
import numpy as np
import soundfile as sf
from scipy.fft import dct
from scipy.signal import stft
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from scripts.acquisition import safe_path, sha256
from scripts.common import ROOT, read, write

PILOT = ROOT / "datasets/voice_pilot"
SPEAKERS = {"train": "Speaker_001", "validation": "Speaker_002", "test": "Speaker_003"}
RATE = 16000
FFT_SIZE = 512


def mel_filters():
    """Compute a 32-band triangular filter bank on the STFT frequency grid."""
    mel = 2595 * np.log10(1 + np.fft.rfftfreq(FFT_SIZE, 1 / RATE) / 700)
    edges = np.linspace(mel[1], mel[-1], 34)
    rising = (mel - edges[:-2, None]) / (edges[1:-1, None] - edges[:-2, None])
    falling = (edges[2:, None] - mel) / (edges[2:, None] - edges[1:-1, None])
    return np.maximum(0, np.minimum(rising, falling))


MEL = mel_filters()


def features(samples):
    """Summarize MFCC trajectories in eight ordered time bins."""
    signal = np.pad(samples, (0, max(0, 400 - len(samples))))
    _, _, spectrum = stft(signal, fs=RATE, nperseg=400, noverlap=240, nfft=FFT_SIZE)
    energy = MEL @ np.abs(spectrum) ** 2
    mfcc = dct(np.log(np.maximum(energy, 1e-10)), axis=0, norm="ortho")[1:14]
    mfcc -= mfcc.mean(axis=1, keepdims=True)
    frames = np.linspace(0, mfcc.shape[1] - 1, 32)
    pooled = np.stack([np.interp(frames, np.arange(mfcc.shape[1]), row) for row in mfcc])
    bins = pooled.reshape(13, 8, 4)
    delta = np.diff(pooled, axis=1)
    return np.concatenate(
        (bins.mean(axis=2).ravel(), bins.std(axis=2).ravel(), delta.mean(axis=1), delta.std(axis=1))
    )


def split_rows(root, name):
    source = root / "prepared/splits/wake_word" / f"{name}.jsonl"
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    if (
        {r["speaker_id"] for r in rows} != {SPEAKERS[name]}
        or {r["wake_word_label"] for r in rows} != {0, 1}
        or not all(r["eligible"] and r["wake_label_text_agrees"] for r in rows)
    ):
        raise ValueError(f"Invalid {name} wake-word split")
    return rows


def matrix(root, rows):
    result = []
    for row in rows:
        audio = safe_path(root, row["audio_path"])
        if sha256(audio) != row["audio_sha256"]:
            raise ValueError(f"Stale audio manifest: {row['recording_id']}")
        samples, rate = sf.read(audio, dtype="float64")
        if rate != RATE or samples.ndim != 1 or not len(samples):
            raise ValueError(f"Invalid WAV: {row['recording_id']}")
        result.append(features(samples))
    return np.stack(result)


def metrics(labels, predicted):
    labels = np.asarray(labels)
    predicted = np.asarray(predicted)
    tn = int(np.sum((labels == 0) & (predicted == 0)))
    fp = int(np.sum((labels == 0) & (predicted == 1)))
    fn = int(np.sum((labels == 1) & (predicted == 0)))
    tp = int(np.sum((labels == 1) & (predicted == 1)))
    return {
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "accuracy": (tn + tp) / len(labels),
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn),
        "f1": (2 * tp) / (2 * tp + fp + fn),
        "false_accept_rate": fp / (fp + tn),
        "false_reject_rate": fn / (fn + tp),
    }


def choose_threshold(labels, probabilities):
    candidates = np.unique(np.r_[0.0, probabilities, 1.0])
    reports = [(float(t), metrics(labels, probabilities >= t)) for t in candidates]
    return max(reports, key=lambda row: (row[1]["f1"], -row[1]["fp"], row[0]))


def fit_and_score(root):
    train = split_rows(root, "train")
    val = split_rows(root, "validation")
    test = split_rows(root, "test")
    hashes = [{r["pcm_sha256"] for r in rows} for rows in (train, val, test)]
    if any(hashes[i] & hashes[j] for i, j in ((0, 1), (0, 2), (1, 2))):
        raise ValueError("Identical audio appears in multiple speaker splits")
    output = root / "experiments/wake_word"
    output.mkdir(parents=True, exist_ok=True)
    train_x = matrix(root, train)
    train_y = [r["wake_word_label"] for r in train]
    val_y = [r["wake_word_label"] for r in val]
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000, random_state=42),
    )
    start = perf_counter()
    model.fit(train_x, train_y)
    training_seconds = perf_counter() - start
    val_scores = model.predict_proba(matrix(root, val))[:, 1]
    threshold, validation = choose_threshold(val_y, val_scores)
    joblib.dump(
        {"model": model, "threshold": threshold, "sample_rate": RATE},
        output / "fekry_wake_word_acoustic.joblib",
        compress=3,
    )

    test_y = [row["wake_word_label"] for row in test]
    probabilities = model.predict_proba(matrix(root, test))[:, 1]
    detected = probabilities >= threshold
    result = {
        "model": "Logistic regression on temporal MFCC statistics",
        "speakers": SPEAKERS,
        "counts": {"train": len(train), "validation": len(val), "test": len(test)},
        "threshold": threshold,
        "threshold_selection": "Highest wake-positive F1 on validation, ties by fewer false positives then higher threshold",
        "training_seconds": training_seconds,
        "validation": validation,
        "acoustic_test": {
            **metrics(test_y, detected),
            "roc_auc": roc_auc_score(test_y, probabilities),
            "average_precision": average_precision_score(test_y, probabilities),
        },
        "asr_trained": False,
    }
    predictions = [
        {
            "id": r["recording_id"],
            "pcm_sha256": r["pcm_sha256"],
            "label": label,
            "probability": float(probability),
            "prediction": int(hit),
        }
        for r, label, probability, hit in zip(test, test_y, probabilities, detected, strict=True)
    ]
    write(output / "acoustic_predictions.json", predictions)
    write(output / "acoustic_metrics.json", result)
    return result


def compare(root):
    output = root / "experiments/wake_word"
    report = read(output / "acoustic_metrics.json")
    actual = read(output / "acoustic_predictions.json")
    baseline = read(output / "whisper_predictions.json")
    current = split_rows(root, "test")
    expected = {r["recording_id"]: r["pcm_sha256"] for r in current}
    if any(
        len(values) != len(expected) or {r["id"]: r["pcm_sha256"] for r in values} != expected
        for values in (actual, baseline)
    ):
        raise ValueError("Baseline and acoustic predictions must cover identical held-out audio")
    by_id = {r["id"]: r["prediction"] for r in baseline}
    labels = [r["label"] for r in actual]
    report["whisper_test"] = metrics(labels, [by_id[r["id"]] for r in actual])
    report["whisper_baseline"] = (
        "Whisper Base multilingual Q5_1, Arabic prompt, existing transcript prefix rule"
    )
    report["test_scope"] = (
        "Clip-level comparison on the same held-out Speaker 003 recordings. No continuous false alarms/hour measured."
    )
    write(root / "reports/wake_word_baseline_comparison.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="store_true", help="Compare saved held-out predictions")
    args = parser.parse_args()
    print(json.dumps(compare(PILOT) if args.compare else fit_and_score(PILOT), indent=2))
