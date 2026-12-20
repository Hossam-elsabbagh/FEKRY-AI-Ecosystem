"""Inspect original speech and derive deterministic 16 kHz mono PCM."""

import hashlib
import math

import numpy as np
from scipy.signal import resample_poly


def inspect(samples, rate, settings, expected_seconds=None):
    if rate <= 0 or samples.ndim != 2 or not len(samples) or not np.isfinite(samples).all():
        raise ValueError("empty_or_corrupt_audio")
    duration = len(samples) / rate
    mono = samples.mean(axis=1)
    dbfs = 20 * np.log10(max(float(np.sqrt(np.mean(mono**2))), 1e-9))
    frame_size = max(1, rate // 50)
    if len(mono) < frame_size:
        frames = mono.reshape(1, -1)
    else:
        frames = mono[: len(mono) // frame_size * frame_size].reshape(-1, frame_size)
    frame_db = 10 * np.log10(np.maximum((frames**2).mean(axis=1), 1e-18))
    active = frame_db >= settings["active_frame_dbfs"]
    noise = float(np.percentile(frame_db, 20))
    clip_ratio = float(np.mean(np.abs(samples) >= settings["clipping_amplitude"]))
    flags = []
    if not settings["min_seconds"] <= duration <= settings["max_seconds"]:
        flags.append("duration_outside_training_range")
    if dbfs < settings["minimum_rms_dbfs"] or active.mean() < settings["min_active_ratio"]:
        flags.append("insufficient_active_audio")
    if clip_ratio > settings["max_clip_ratio"]:
        flags.append("clipping")
    if (
        expected_seconds is not None
        and abs(duration - expected_seconds) > settings["max_duration_gap_seconds"]
    ):
        flags.append("transcript_duration_mismatch")
    return mono, {
        "duration_seconds": duration,
        "rms_dbfs": float(dbfs),
        "active_ratio": float(active.mean()),
        "noise_floor_dbfs_proxy": noise,
        "clipping_ratio": clip_ratio,
        "quality_flags": flags,
    }


def convert(mono, original_rate, target_rate=16000):
    factor = math.gcd(original_rate, target_rate)
    converted = (
        mono
        if original_rate == target_rate
        else resample_poly(mono, target_rate // factor, original_rate // factor)
    )
    return np.clip(np.rint(converted * 32768), -32768, 32767).astype("<i2")


def canonical_hash(pcm):
    return hashlib.sha256(pcm.tobytes()).hexdigest()


def coarse_fingerprint(pcm):
    """An inexpensive fixed-grid fingerprint for candidate review only."""
    blocks = np.array_split(pcm.astype("float64") / 32768, 24)
    energy = np.array([np.sqrt((block**2).mean()) for block in blocks if len(block)])
    if len(energy) != 24:
        return None
    result = 0
    for bit in energy >= np.median(energy):
        result = (result << 1) | int(bit)
    return f"{result:06x}"
