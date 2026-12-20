"""Local microphone demo for the FEKRY transcript wake rule."""

import argparse
import subprocess
from pathlib import Path
from queue import Empty, Full, Queue
from tempfile import TemporaryDirectory
from time import monotonic

from ml.preprocessing.audio.quality import convert
from scripts.common import CACHE, ROOT
from scripts.phase1_media import wake


def detect(audio):
    runner = CACHE / "smoke/whisper-cpp/Release/whisper-cli.exe"
    model = ROOT / "models/quantized/asr/ggml-base-q5_1.bin"
    with TemporaryDirectory() as directory:
        result = Path(directory) / "transcript"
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
                "ar",
                "-otxt",
                "-of",
                str(result),
            ],
            check=True,
            capture_output=True,
            timeout=90,
        )
        text = result.with_suffix(".txt").read_text(encoding="utf-8", errors="replace").strip()
    return text, wake(text)


def show(audio):
    text, triggered = detect(audio)
    print("Whisper:", text or "(empty)")
    print("WAKE WORD DETECTED" if triggered else "NO WAKE WORD DETECTED")


def listen(sd, sf, rate, seconds):
    import numpy as np

    windows = Queue(maxsize=1)
    block_size = int(1.5 * rate)
    previous = None

    def collect(indata, _frames, _timestamp, status):
        nonlocal previous
        if status.input_overflow:
            previous = None
        current = indata[:, 0].copy()
        if previous is not None:
            window = np.concatenate((previous, current))
            # Keep the latest window when inference is slower than capture.
            if windows.full():
                try:
                    windows.get_nowait()
                except Empty:
                    pass
            try:
                windows.put_nowait(window)
            except Full:
                pass
        previous = current

    end = monotonic() + seconds if seconds else float("inf")
    last_detection = float("-inf")
    with (
        TemporaryDirectory() as directory,
        sd.InputStream(
            samplerate=rate, channels=1, dtype="float32", blocksize=block_size, callback=collect
        ),
    ):
        print("LISTENING: say يا فكري. Ctrl+C to stop.", flush=True)
        wav = Path(directory) / "microphone.wav"
        while monotonic() < end:
            try:
                signal = windows.get(timeout=min(0.5, max(0, end - monotonic())))
            except Empty:
                continue
            if np.sqrt(np.mean(signal**2)) < 0.003:
                continue
            sf.write(wav, convert(signal, rate), 16000, subtype="PCM_16")
            try:
                text, triggered = detect(wav)
            except (OSError, subprocess.SubprocessError) as error:
                print(f"Could not check this window: {error}", flush=True)
                continue
            print("Whisper:", text or "(empty)", flush=True)
            if triggered:
                if monotonic() - last_detection >= 4:
                    print("WAKE WORD DETECTED", flush=True)
                    last_detection = monotonic()
            else:
                print("NO WAKE WORD DETECTED", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wav", type=Path, help="Check an existing 16 kHz WAV instead")
    parser.add_argument("--listen", action="store_true", help="Listen without pressing Enter")
    parser.add_argument(
        "--seconds", type=int, default=0, help="Stop listening after this many seconds"
    )
    args = parser.parse_args()
    if args.seconds < 0:
        parser.error("--seconds must be nonnegative")
    if args.wav:
        show(args.wav.resolve())
        return

    import sounddevice as sd
    import soundfile as sf

    microphone = sd.query_devices(kind="input")
    rate = int(microphone["default_samplerate"])
    print(f"Microphone: {microphone['name']}")
    if args.listen:
        try:
            listen(sd, sf, rate, args.seconds)
        except KeyboardInterrupt:
            pass
        print("LISTENING STOPPED", flush=True)
        return
    print("Say: يا فكري اعرض مهامي")
    while True:
        command = input("Press Enter to record for 3 seconds, or type q to quit: ").strip().lower()
        if command == "q":
            return
        if command:
            continue
        print("Recording now. Speak.")
        try:
            signal = sd.rec(3 * rate, samplerate=rate, channels=1, dtype="float32", blocking=True)
            with TemporaryDirectory() as directory:
                wav = Path(directory) / "microphone.wav"
                sf.write(wav, convert(signal[:, 0], rate), 16000, subtype="PCM_16")
                print("Checking locally...")
                show(wav)
        except (OSError, sd.PortAudioError, subprocess.SubprocessError) as error:
            print(f"Could not complete the check: {error}")


if __name__ == "__main__":
    main()
