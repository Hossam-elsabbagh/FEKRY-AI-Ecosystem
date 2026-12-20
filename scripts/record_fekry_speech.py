"""Collect FEKRY recording prompts locally without modifying the prompt corpus."""

import argparse
import json
import re
import sys
import wave
from collections import Counter
from datetime import UTC, datetime
from hashlib import file_digest
from math import gcd
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from uuid import uuid4

from filelock import FileLock, Timeout

from scripts.common import ROOT, read, write
from scripts.validate_contracts import jsonl, validator

SPEECH = ROOT / "data/custom/speech"
STORE = SPEECH / "private"
PROMPTS = "data/custom/speech/recording_prompts.jsonl"
RATE = 16000
WIDTH = 2
MAX_SECONDS = 45
IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,40}")


def load_prompts():
    rows = [row for _, row in jsonl(PROMPTS)]
    prompts = {row["id"]: row for row in rows}
    if len(prompts) != len(rows):
        raise ValueError("The prompt plan contains duplicate IDs.")
    return prompts


def bind_slot(store, slot, speaker=None, consent=None):
    path = store / "speaker_assignments.json"
    mapping = read(path, {})
    existing = mapping.get(slot)
    if existing:
        if (speaker and speaker != existing["speaker_id"]) or (
            consent and consent != existing["consent_ref"]
        ):
            raise ValueError(f"{slot} already belongs to a different speaker or consent reference.")
        return existing
    if not speaker or not consent:
        raise ValueError(
            "For a new slot, enter --speaker and --consent-ref after obtaining consent."
        )
    if not all(IDENTIFIER.fullmatch(value) for value in (speaker, consent)):
        raise ValueError("Use short pseudonymous IDs containing letters, numbers, _ or -.")
    if any(info["speaker_id"].casefold() == speaker.casefold() for info in mapping.values()):
        raise ValueError("This speaker is already assigned to another slot.")
    mapping[slot] = {"speaker_id": speaker, "consent_ref": consent}
    write(path, mapping)
    return mapping[slot]


def take_path(store, prompt):
    return store / "recordings" / prompt["speaker_slot"] / prompt["id"]


def audio_hash(path):
    with path.open("rb") as audio:
        return file_digest(audio, "sha256").hexdigest()


def save_take(store, prompt, assignment, session, pcm, transcript):
    final = take_path(store, prompt)
    if final.exists():
        raise ValueError(f"{prompt['id']} already has a saved take.")
    transcript = transcript.strip()
    if not transcript:
        raise ValueError("A transcript is required.")
    if len(pcm) % WIDTH or not RATE * WIDTH // 4 <= len(pcm) <= MAX_SECONDS * RATE * WIDTH:
        raise ValueError("A take must contain 0.25 to 45 seconds of whole PCM samples.")
    final.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=final.parent) as temporary:
        staged = Path(temporary) / "take"
        staged.mkdir()
        audio = staged / "audio.wav"
        with wave.open(str(audio), "wb") as stream:
            stream.setparams((1, WIDTH, RATE, 0, "NONE", "not compressed"))
            stream.writeframes(pcm)
        row = {
            "id": f"REC-{prompt['id']}",
            "group_id": prompt["group_id"],
            "source": "consented_collection",
            "review_status": "pending_human_review",
            "split": prompt["collection_split"],
            "audio_path": (final / "audio.wav").relative_to(store).as_posix(),
            **assignment,
            "session_id": session,
            "transcript": transcript,
            "spoken_form": prompt["spoken_form"],
            "sample_rate_hz": RATE,
            "channels": 1,
            "format": "wav_pcm",
            "duration_seconds": len(pcm) / (RATE * WIDTH),
            "conditions": {
                "prompt_id": prompt["id"],
                "speaker_slot": prompt["speaker_slot"],
                "linked_command_id": prompt["linked_command_id"],
                "prompt_text": prompt["prompt"],
                "recorded_at": datetime.now(UTC).isoformat(),
                "audio_sha256": audio_hash(audio),
            },
        }
        write(staged / "record.json", row)
        staged.rename(final)
    return row


def export_manifest(store, prompts):
    check = validator(read(SPEECH / "schema.json"))
    assignments = read(store / "speaker_assignments.json", {})
    rows = []
    known = {take_path(store, prompt) for prompt in prompts.values()}
    for metadata in (store / "recordings").glob("*/*/record.json"):
        # Interrupted takes are nested inside an unpublished temporary directory.
        if metadata.parent not in known:
            raise ValueError(f"Unknown recording folder: {metadata.parent}")
    for prompt in prompts.values():
        directory = take_path(store, prompt)
        if not directory.exists():
            continue
        metadata = directory / "record.json"
        audio = directory / "audio.wav"
        row = read(metadata)
        if row is None or not audio.is_file():
            raise ValueError(f"Incomplete saved take for {prompt['id']}.")
        error = next(check.iter_errors(row), None)
        if error:
            raise ValueError(f"Invalid recording metadata for {prompt['id']}: {error.message}")
        expected = {
            "id": f"REC-{prompt['id']}",
            "group_id": prompt["group_id"],
            "split": prompt["collection_split"],
            "spoken_form": prompt["spoken_form"],
            "audio_path": audio.relative_to(store).as_posix(),
            **assignments[prompt["speaker_slot"]],
        }
        references = {
            "speaker_slot": prompt["speaker_slot"],
            "prompt_id": prompt["id"],
            "linked_command_id": prompt["linked_command_id"],
            "prompt_text": prompt["prompt"],
        }
        if any(row[key] != value for key, value in expected.items()) or any(
            row["conditions"].get(key) != value for key, value in references.items()
        ):
            raise ValueError(f"Recording metadata mismatches the collection plan: {prompt['id']}.")
        with wave.open(str(audio), "rb") as stream:
            measured = (stream.getnchannels(), stream.getsampwidth(), stream.getframerate())
            frames = stream.getnframes()
            if (
                measured != (1, WIDTH, RATE)
                or not frames
                or frames / RATE != row["duration_seconds"]
            ):
                raise ValueError(f"WAV format or duration mismatch: {prompt['id']}.")
        if audio_hash(audio) != row["conditions"]["audio_sha256"]:
            raise ValueError(f"WAV checksum mismatch: {prompt['id']}.")
        rows.append(row)
    destination = store / "manifest.jsonl"
    with NamedTemporaryFile(
        dir=store, delete=False, mode="w", encoding="utf-8", newline="\n"
    ) as out:
        temporary = Path(out.name)
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    try:
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination, rows


def input_rate(sd, device):
    try:
        sd.check_input_settings(device=device, channels=1, dtype="int16", samplerate=RATE)
    except sd.PortAudioError:
        rate = int(sd.query_devices(device, "input")["default_samplerate"])
        sd.check_input_settings(device=device, channels=1, dtype="int16", samplerate=rate)
        return rate
    return RATE


def capture(sd, device, rate):
    chunks = bytearray()
    interrupted = False
    limit = rate * WIDTH * MAX_SECONDS

    def callback(indata, _frames, _when, status):
        nonlocal interrupted
        interrupted |= bool(status.input_overflow)
        chunks.extend(bytes(indata)[: limit - len(chunks)])
        if len(chunks) >= limit:
            raise sd.CallbackStop

    with sd.RawInputStream(
        device=device, samplerate=rate, channels=1, dtype="int16", callback=callback
    ):
        input("Recording now. Press Enter to stop (45 seconds maximum)… ")
    if interrupted:
        raise ValueError("Audio input dropped samples. Re-record this sentence.")
    if len(chunks) >= limit:
        raise ValueError("The recording reached 45 seconds. Re-record this sentence.")
    if rate == RATE:
        return bytes(chunks)

    import numpy as np
    from scipy.signal import resample_poly

    factor = gcd(RATE, rate)
    raw = np.frombuffer(chunks, dtype="<i2").astype(np.float32)
    return (
        resample_poly(raw, RATE // factor, rate // factor)
        .round()
        .clip(-32768, 32767)
        .astype("<i2")
        .tobytes()
    )


def record_session(store, prompts, args):
    import numpy as np
    import sounddevice as sd

    selected = [prompt for prompt in prompts.values() if prompt["speaker_slot"] == args.slot]
    if not selected:
        raise ValueError("Choose a slot from SLOT-01 through SLOT-30.")
    try:
        rate = input_rate(sd, args.device)
    except sd.PortAudioError as error:
        raise ValueError(f"Could not configure the microphone: {error}") from error
    assignment = bind_slot(store, args.slot, args.speaker, args.consent_ref)
    session = f"{args.slot}-{uuid4().hex[:12]}"
    done = sum((take_path(store, prompt) / "record.json").is_file() for prompt in selected)
    print(f"{args.slot} | {done}/{len(selected)} saved | audio stays local.")
    for index, prompt in enumerate(selected, 1):
        if (take_path(store, prompt) / "record.json").is_file():
            continue
        print(f"\n{index}/{len(selected)}  {prompt['prompt']}")
        while True:
            start = input("[Enter] record, [s] skip, [q] quit: ").strip().lower()
            if start == "q":
                return
            if start == "s":
                break
            if start:
                continue
            try:
                pcm = capture(sd, args.device, rate)
            except (ValueError, sd.PortAudioError) as error:
                print(error)
                continue
            samples = np.frombuffer(pcm, dtype="<i2")
            if len(samples) < RATE // 4 or np.abs(samples.astype(np.int32)).max() < 100:
                print("Too short or nearly silent. Check the mic and try again.")
                continue
            while True:
                action = (
                    input(
                        "[p] play, [a] exact prompt, [e] enter spoken text, [r] redo, [s] skip, [q] quit: "
                    )
                    .strip()
                    .lower()
                )
                if action == "p":
                    try:
                        sd.play(samples, RATE, blocking=True)
                    except sd.PortAudioError as error:
                        print(f"Playback unavailable: {error}")
                    continue
                if action == "q":
                    return
                if action in {"a", "e"}:
                    transcript = (
                        prompt["prompt"] if action == "a" else input("Actual transcript: ").strip()
                    )
                    if not transcript:
                        print("Enter the spoken words, or choose redo.")
                        continue
                    row = save_take(store, prompt, assignment, session, pcm, transcript)
                    done += 1
                    print(f"Saved {done}/{len(selected)} · {row['duration_seconds']:.2f} s")
                    break
                if action in {"r", "s"}:
                    break
            if action != "r":
                break


def print_status(store, prompts):
    planned = Counter(prompt["speaker_slot"] for prompt in prompts.values())
    saved = Counter(
        prompt["speaker_slot"]
        for prompt in prompts.values()
        if (take_path(store, prompt) / "record.json").is_file()
    )
    for slot in sorted(planned):
        print(f"{slot}  {saved[slot]:2d}/{planned[slot]}")
    print(f"Total: {sum(saved.values())}/{len(prompts)} saved")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("devices", help="List microphones and device numbers.")
    commands.add_parser("status", help="Show progress by speaker slot.")
    commands.add_parser("export", help="Verify audio and export a private JSONL manifest.")
    record = commands.add_parser("record", help="Start or resume a participant session.")
    record.add_argument("--slot", required=True)
    record.add_argument("--speaker", help="Anonymous speaker ID for the first session.")
    record.add_argument("--consent-ref", help="Reference to a consent record held separately.")
    record.add_argument("--device", type=int, help="Optional input device number.")
    args = parser.parse_args()
    try:
        if args.command == "devices":
            import sounddevice as sd

            devices = [
                (index, device["name"])
                for index, device in enumerate(sd.query_devices())
                if device["max_input_channels"]
            ]
            if not devices:
                print("No microphone detected. Connect one and allow microphone access.")
                return 1
            for index, name in devices:
                print(f"{index}: {name}")
            return 0
        prompts = load_prompts()
        if args.command == "status":
            print_status(STORE, prompts)
            return 0
        STORE.mkdir(parents=True, exist_ok=True)
        with FileLock(STORE / "session.lock", timeout=0):
            if args.command == "record":
                record_session(STORE, prompts, args)
            else:
                path, rows = export_manifest(STORE, prompts)
                minutes = sum(row["duration_seconds"] for row in rows) / 60
                print(f"Exported {len(rows)} verified recordings ({minutes:.2f} minutes) to {path}")
        return 0
    except (EOFError, KeyboardInterrupt):
        print("\nSession ended. Accepted recordings are saved.")
        return 0
    except Timeout:
        print("Another recording or export session is active.", file=sys.stderr)
        return 1
    except (OSError, ValueError, ImportError, LookupError, wave.Error) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
