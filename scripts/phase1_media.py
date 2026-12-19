"""Offline media probes. Synthetic speech is never scored as human speaker data."""

import ctypes as ct
import json
import re
import time
from pathlib import Path

from scripts.phase1_baseline import OUT


def synth(text, path, voice="ar"):
    import espeakng_loader as loader
    import numpy as np
    import soundfile as sf

    lib = loader.load_library()
    rate = lib.espeak_Initialize(2, 0, str(Path(loader.get_data_path()).parent).encode(), 0)
    if rate <= 0 or lib.espeak_SetVoiceByName(voice.encode()):
        raise RuntimeError("eSpeak voice unavailable")
    chunks = []

    @ct.CFUNCTYPE(ct.c_int, ct.POINTER(ct.c_short), ct.c_int, ct.c_void_p)
    def capture(samples, n, events):
        if samples and n:
            chunks.append(ct.string_at(samples, 2 * n))
        return 0

    lib.espeak_SetSynthCallback(capture)
    data = text.encode()
    if lib.espeak_Synth(data, len(data) + 1, 0, 1, 0, 1, None, None) or not chunks:
        raise RuntimeError("Speech synthesis failed")
    lib.espeak_Terminate()
    signal = np.frombuffer(b"".join(chunks), dtype=np.int16)
    sf.write(path, signal, rate)
    return len(signal) / rate


def ocr(image):
    import tesserocr

    with tesserocr.PyTessBaseAPI(
        path=str(Path("models/pretrained/ocr").resolve()),
        lang="ara+eng",
        psm=tesserocr.PSM.SINGLE_LINE,
    ) as engine:
        engine.SetImage(image)
        return engine.GetUTF8Text().strip()


def wake(text):
    cleaned = re.sub("[ً-ْـ]", "", text.strip())
    return bool(re.match(r"^(?:يا\s*فكر[ىي]|ya\s+f[eia]kr[yie])\b", cleaned, re.IGNORECASE))


def asr(records):
    import soundfile as sf
    from jiwer import wer
    from pywhispercpp.model import Model
    from scipy.signal import resample_poly

    results = {}
    for size in ("tiny", "base"):
        path = Path(f"models/quantized/asr/ggml-{size}-q5_1.bin")
        model = Model(str(path.resolve()), n_threads=4, print_progress=False, print_realtime=False)
        predictions = []
        for row in records:
            audio, rate = sf.read(row["wav"], dtype="float32", always_2d=True)
            audio = resample_poly(audio.mean(1), 16000, rate).astype("float32")
            segments = model.transcribe(audio, language=row.get("language", "ar"))
            predictions.append(" ".join(s.text.strip() for s in segments))
        clean = lambda s: re.sub(r"[^\w ]", "", s.lower()).strip()
        results[size] = {
            "predictions": predictions,
            "wer": wer(
                [clean(row["reference"]) for row in records], [clean(s) for s in predictions]
            ),
        }
        labelled = [(r["wake"], wake(p)) for r, p in zip(records, predictions) if "wake" in r]
        if labelled:
            results[size]["wake_errors"] = sum(a != b for a, b in labelled)
            results[size]["wake_count"] = len(labelled)
    return results


if __name__ == "__main__":
    import sys

    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1:
        print(json.dumps(asr(json.loads(Path(sys.argv[1]).read_text(encoding="utf8")))))
    else:
        from jiwer import cer
        from PIL import Image, ImageDraw, ImageFont

        font = ImageFont.truetype("arial.ttf", 52)
        report = {}
        for lang, text in [("en", "List my tasks"), ("ar", "اعرض مهامي")]:
            image = Image.new("RGB", (620, 110), "white")
            from PIL import features

            display = text
            if lang == "ar" and not features.check("raqm"):
                import arabic_reshaper
                from bidi.algorithm import get_display

                display = get_display(arabic_reshaper.reshape(text))
            ImageDraw.Draw(image).text((25, 12), display, font=font, fill="black")
            result = ocr(image)
            report[lang] = {"reference": text, "ocr": result, "cer": cer(text, result)}
        start = time.perf_counter()
        wav = OUT / "arabic.wav"
        report["seconds"] = synth("يا فكري اعرض مهامي", str(wav))
        report["synthesis_ms"] = 1000 * (time.perf_counter() - start)
        print(json.dumps(report), flush=True)
        (OUT / "media.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        recordings = [{"wav": str(wav), "reference": "يا فكري اعرض مهامي", "wake": True}]
        (OUT / "asr.json").write_text(json.dumps(asr(recordings), indent=2), encoding="utf8")
