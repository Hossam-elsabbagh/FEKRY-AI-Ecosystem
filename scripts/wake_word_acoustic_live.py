"""Listen locally with the fitted FEKRY acoustic wake-word pilot."""

import argparse
import json
import re
import subprocess
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Empty, Full, Queue
from tempfile import TemporaryDirectory
from time import monotonic, perf_counter

import joblib
import numpy as np
import sounddevice as sd
import soundfile as sf

from ml.preprocessing.audio.quality import convert
from ml.preprocessing.text.egyptian import normalize
from scripts.common import ROOT
from scripts.wake_word_laptop_demo import detect
from scripts.wake_word_pilot_train import RATE, features
from scripts.wake_word_template_match import calibrate, similarity

CHECKPOINT = ROOT / "datasets/voice_pilot/experiments/wake_word/fekry_wake_word_acoustic.joblib"


def score(model, samples, rate):
    pcm = convert(samples, rate, RATE)
    return float(model.predict_proba(features(pcm.astype("float64") / 32768)[None, :])[0, 1])


def verify(signal, rate):
    """Run the existing Whisper wake rule on the audio that triggered the candidate."""
    with TemporaryDirectory() as directory:
        clip = Path(directory) / "candidate.wav"
        sf.write(clip, convert(signal, rate), RATE, subtype="PCM_16")
        return detect(clip)


def within_one_edit(word, target):
    if len(word) == len(target):
        return sum(left != right for left, right in zip(word, target, strict=True)) <= 1
    short, long = sorted((word, target), key=len)
    return len(long) == len(short) + 1 and any(
        long[:index] + long[index + 1 :] == short for index in range(len(long))
    )


def flexible_wake(text):
    """Accept a near-match name only after an explicit opening wake cue."""
    cleaned = normalize(text, "nlu").casefold().replace("ى", "ي")
    cleaned = re.sub(r"^[^\w]+", "", cleaned)
    arabic = re.match(r"يا[\s،,:-]*([ء-ي]+)", cleaned)
    if arabic:
        return within_one_edit(arabic[1], "فكري")
    latin = re.match(r"ya[\s,:-]+([a-z]+)", cleaned)
    return bool(latin and any(within_one_edit(latin[1], word) for word in ("fekry", "fikri")))


def listen(
    model,
    thresholds,
    phase_seconds,
    confirmation_windows=None,
    whisper=False,
    compare_flexible=False,
    template_matcher=None,
):
    microphone = sd.query_devices(kind="input")
    rate = int(microphone["default_samplerate"])
    hop = round(0.45 * rate)
    blocks = deque(maxlen=4)
    frames = Queue(maxsize=1)

    def capture(indata, _frames, _time, status):
        if status.input_overflow:
            blocks.clear()
        blocks.append(indata[:, 0].copy())
        if len(blocks) < blocks.maxlen:
            return
        window = np.concatenate(blocks)
        try:
            frames.put_nowait(window)
        except Full:
            pass

    print(f"Microphone: {microphone['name']} | thresholds={thresholds}", flush=True)
    print("The detector reports events only. Ctrl+C stops the microphone.", flush=True)
    stats = Counter()
    needed = confirmation_windows or dict.fromkeys(thresholds, 1)
    pending = []
    with (
        ThreadPoolExecutor(max_workers=1) as confirmer,
        sd.InputStream(
            samplerate=rate, channels=1, dtype="float32", blocksize=hop, callback=capture
        ),
    ):
        phases = [
            ("WAKE_PHRASE", "قول «يا فكري» كذا مرة وسيب ثانيتين بين كل مرة."),
            ("ORDINARY_SPEECH", "اتكلم كلام عادي من غير «يا فكري»، مثلاً «أنا رايح الجامعة بكرة»."),
        ]
        for name, prompt in phases:
            last_event = dict.fromkeys(thresholds, float("-inf"))
            streak = dict.fromkeys(thresholds, 0)
            previous_window = None
            last_window = float("-inf")
            print(f"PHASE {name}: {prompt}", flush=True)
            start = monotonic()
            end = start + phase_seconds
            while monotonic() < end:
                try:
                    window = frames.get(timeout=min(0.25, max(0, end - monotonic())))
                except Empty:
                    continue
                # A short guard keeps overlap from the prior phase out of phase counts.
                now = monotonic()
                if now - last_window > 0.45 * 1.5:
                    streak = dict.fromkeys(thresholds, 0)
                    previous_window = None
                last_window = now
                if now - start < 1.8 or np.sqrt(np.mean(window**2)) < 0.003:
                    streak = dict.fromkeys(thresholds, 0)
                    previous_window = None
                    continue
                probability = score(model, window, rate)
                stats[name, "windows"] += 1
                for version, threshold in thresholds.items():
                    streak[version] = streak[version] + 1 if probability >= threshold else 0
                    if streak[version] >= needed[version] and now - last_event[version] >= 1.8:
                        last_event[version] = now
                        streak[version] = 0
                        stats[name, version] += 1
                        print(
                            f"DETECTED [{name}/{version}] +{now - start:.1f}s "
                            f"score={probability:.4f}",
                            flush=True,
                        )
                        if whisper or template_matcher is not None:
                            candidate = (
                                np.concatenate((previous_window[:hop], window))
                                if previous_window is not None
                                else window
                            )
                            if template_matcher is not None:
                                templates, template_thresholds = template_matcher
                                scoring_start = perf_counter()
                                pcm = convert(candidate, rate, RATE).astype("float64") / 32768
                                match = similarity(pcm, templates)
                                delay = perf_counter() - scoring_start
                                outcomes = []
                                for version, match_threshold in template_thresholds.items():
                                    accepted = match >= match_threshold
                                    stats[name, version] += int(accepted)
                                    outcomes.append(
                                        f"{version}={'ACCEPT' if accepted else 'REJECT'}"
                                    )
                                print(
                                    f"TEMPLATE [{name}] candidate=+{now - start:.2f}s "
                                    f"{' '.join(outcomes)} "
                                    f"score={match:.4f} delay={delay:.4f}s",
                                    flush=True,
                                )
                        if whisper:
                            pending.append(
                                (
                                    name,
                                    now - start,
                                    confirmer.submit(
                                        timed_verification,
                                        candidate,
                                        rate,
                                        now,
                                        name,
                                        now - start,
                                        compare_flexible,
                                    ),
                                )
                            )
                previous_window = window
                print(f"SCORE [{name}] {probability:.4f}", flush=True)
            totals = "; ".join(f"{version}={stats[name, version]}" for version in thresholds)
            print(
                f"SUMMARY {name}: {stats[name, 'windows']} active windows; {totals}",
                flush=True,
            )
    if whisper:
        for phase, _, future in pending:
            confirmed, flexible, _, error = future.result()
            if error:
                stats[phase, "verification_errors"] += 1
            elif confirmed:
                stats[phase, "whisper_confirmed"] += 1
            if flexible:
                stats[phase, "flexible_confirmed"] += 1
    if whisper or template_matcher is not None:
        for phase, _ in phases:
            counts = {"candidates": stats[phase, "two_windows"]}
            if whisper:
                counts["whisper_confirmed"] = stats[phase, "whisper_confirmed"]
                counts["errors"] = stats[phase, "verification_errors"]
            if template_matcher is not None:
                counts.update({version: stats[phase, version] for version in template_matcher[1]})
            if compare_flexible:
                counts["flexible_confirmed"] = stats[phase, "flexible_confirmed"]
            print(
                f"PAIRED {phase}: " + "; ".join(f"{key}={value}" for key, value in counts.items()),
                flush=True,
            )
    print("LISTENING STOPPED", flush=True)


def timed_verification(signal, rate, started, phase, timestamp, compare_flexible):
    try:
        text, confirmed = verify(signal, rate)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        text, confirmed, error = "", False, True
    else:
        error = False
    flexible = not error and (confirmed or (compare_flexible and flexible_wake(text)))
    delay = monotonic() - started
    outcome = "ERROR" if error else "ACCEPT" if confirmed else "REJECT"
    print(f"WHISPER {outcome} [{phase}] candidate=+{timestamp:.2f}s delay={delay:.3f}s", flush=True)
    if compare_flexible:
        print(
            "TRANSCRIPT "
            + json.dumps(
                {
                    "phase": phase,
                    "candidate_seconds": round(timestamp, 3),
                    "text": text,
                    "strict": confirmed,
                    "flexible": flexible,
                    "delay_seconds": round(delay, 3),
                    "error": error,
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
    return confirmed, flexible, delay, error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase-seconds", type=int, default=20)
    parser.add_argument("--compare-threshold", type=float)
    parser.add_argument("--compare-confirmation", type=int, nargs="+", metavar="WINDOWS")
    parser.add_argument(
        "--verify-whisper",
        action="store_true",
        help="Compare two-window triggers with Whisper verification",
    )
    parser.add_argument(
        "--compare-flexible",
        action="store_true",
        help="Compare strict and flexible rules on the same Whisper transcript",
    )
    parser.add_argument(
        "--compare-templates",
        action="store_true",
        help="Compare recorded audio templates against the existing Whisper rule",
    )
    parser.add_argument("--compare-template-thresholds", action="store_true")
    args = parser.parse_args()
    if args.compare_flexible or args.compare_templates:
        args.verify_whisper = True
    if args.phase_seconds < 4:
        parser.error("--phase-seconds must be at least 4")
    if args.compare_threshold is not None and not 0 <= args.compare_threshold <= 1:
        parser.error("--compare-threshold must be between 0 and 1")
    if args.compare_confirmation and any(count < 2 for count in args.compare_confirmation):
        parser.error("--compare-confirmation requires at least two windows")
    if (args.verify_whisper or args.compare_template_thresholds) and args.compare_confirmation:
        parser.error("Verification comparisons already use two consecutive windows")
    fitted = joblib.load(CHECKPOINT)  # locally trained FEKRY checkpoint
    if fitted["sample_rate"] != RATE:
        raise ValueError("Unexpected model sample rate")
    thresholds = {"before": fitted["threshold"]}
    if args.compare_threshold is not None:
        thresholds["after"] = args.compare_threshold
    confirmation = None
    if args.compare_confirmation:
        threshold = (
            fitted["threshold"] if args.compare_threshold is None else args.compare_threshold
        )
        confirmation = {
            "one_window": 1,
            **{f"{count}_windows": count for count in sorted(set(args.compare_confirmation))},
        }
        thresholds = dict.fromkeys(confirmation, threshold)
        print(f"Consecutive window counts: {', '.join(map(str, confirmation.values()))}.")
    if args.verify_whisper or args.compare_template_thresholds:
        thresholds = {
            "two_windows": args.compare_threshold
            if args.compare_threshold is not None
            else fitted["threshold"]
        }
        confirmation = {"two_windows": 2}
    template_matcher = None
    if args.compare_templates or args.compare_template_thresholds:
        templates, threshold, report = calibrate(
            tuned_floor=0.66 if args.compare_template_thresholds else None
        )
        template_thresholds = {"template_before": threshold}
        if args.compare_template_thresholds:
            template_thresholds["template_after"] = report["comparison"]["after"]["threshold"]
        template_matcher = (templates, template_thresholds)
        print(
            f"Template confirmation: {report['template_count']} clips, thresholds={template_thresholds}"
        )
    try:
        listen(
            fitted["model"],
            thresholds,
            args.phase_seconds,
            confirmation,
            args.verify_whisper,
            args.compare_flexible,
            template_matcher,
        )
    except KeyboardInterrupt:
        print("LISTENING STOPPED", flush=True)


if __name__ == "__main__":
    main()
