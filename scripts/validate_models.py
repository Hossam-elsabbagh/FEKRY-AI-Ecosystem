if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import argparse
import os
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

from scripts.acquisition import sha256
from scripts.common import CACHE, RESULTS, ROOT, read, write

MODELS = ROOT / "models/manifests/model_registry.json"
OUTPUT = RESULTS / "model_validation.json"
SAMPLE = CACHE / "smoke/jfk.wav"


def verify_files(entry):
    for file in entry["files"]:
        path = ROOT / file["path"]
        if (
            not path.is_file()
            or path.stat().st_size != file["bytes"]
            or sha256(path) != file["sha256"]
        ):
            raise ValueError(f"Integrity check failed: {path.name}")
        with path.open("rb") as stream:
            header = stream.read(12)
        if path.suffix == ".gguf" and (
            header[:4] != b"GGUF" or struct.unpack("<I", header[4:8])[0] not in {2, 3}
        ):
            raise ValueError(f"Invalid GGUF header: {path.name}")
        if (
            path.name.startswith("ggml-")
            and path.suffix == ".bin"
            and (len(header) < 12 or struct.unpack("<I", header[:4])[0] != 0x67676D6C)
        ):
            raise ValueError(f"Invalid Whisper GGML header: {path.name}")
        if path.suffix == ".traineddata":
            entries = struct.unpack("<i", header[:4])[0]
            if not 1 <= entries <= 64 or path.stat().st_size < 4 + entries * 8:
                raise ValueError(f"Invalid OCR language file header: {path.name}")


def native_smoke(entry, result):
    folder = CACHE / "smoke"
    ggml = entry["format"] == "GGML"
    runtime = folder / ("whisper-cpp" if ggml else "llama-cpp")
    names = ["whisper-cli.exe"] if ggml else ["llama-completion.exe", "llama-cli.exe"]
    executable = next((path for name in names for path in runtime.rglob(name)), None)
    if executable is None or (ggml and not SAMPLE.is_file()):
        result.update(
            load="BLOCKED",
            inference="NOT RUN",
            detail="Portable native runtime or sample unavailable",
        )
        return
    files = [
        ROOT / row["path"]
        for row in entry["files"]
        if Path(row["path"]).suffix in {".bin", ".gguf"}
    ]
    observations = []
    for model in files:
        arguments = (
            ["-m", str(model), "-f", str(SAMPLE), "-l", "en", "-t", "2", "-ng", "-nt", "-np"]
            if ggml
            else [
                "-m",
                str(model),
                "-p",
                "Say hello in three words.",
                "-n",
                "8",
                "-c",
                "256",
                "-t",
                "2",
                "-ngl",
                "0",
                "-no-cnv",
                "--no-display-prompt",
            ]
        )
        start = time.perf_counter()
        run = subprocess.run(
            [str(executable), *arguments],
            cwd=executable.parent,
            input="",
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
            timeout=75,
        )
        if run.returncode or not run.stdout.strip():
            raise RuntimeError(
                f"Native smoke exited {run.returncode}: {(run.stderr or run.stdout)[-400:]}"
            )
        observations.append(
            {
                "file": model.name,
                "output_characters": len(run.stdout.strip()),
                "end_to_end_ms": round((time.perf_counter() - start) * 1000, 2),
            }
        )
    result.update(
        load="PASSED",
        inference="PASSED",
        native_executable=executable.name,
        native_results=observations,
        inference_ms=sum(row["end_to_end_ms"] for row in observations),
        timing_scope="Native subprocess runtime including model load",
    )


def ocr_smoke(folder, result):
    import unicodedata
    from tempfile import TemporaryDirectory

    import pytesseract
    from PIL import Image, ImageDraw

    portable = CACHE / "smoke/tesseract/tesseract.exe"
    executable = str(portable) if portable.is_file() else shutil.which("tesseract")
    if not executable:
        result.update(load="BLOCKED", inference="NOT RUN", detail="Tesseract runtime unavailable")
        return
    pytesseract.pytesseract.tesseract_cmd = executable
    os.environ["TESSDATA_PREFIX"] = folder
    languages = pytesseract.get_languages()
    if not {"ara", "eng"} <= set(languages):
        raise ValueError("Tesseract could not find both installed language packs")
    result.update(load="PASSED", native_version=str(pytesseract.get_tesseract_version()))
    english = Image.new("RGB", (350, 90), "white")
    ImageDraw.Draw(english).text((20, 16), "FEKRY OCR", fill="black", font_size=42)
    start = time.perf_counter()
    text = pytesseract.image_to_string(english, config="--psm 7", lang="eng", timeout=20)
    if text.strip() != "FEKRY OCR":
        raise ValueError(f"Unexpected English smoke text: {text.strip()!r}")
    cases = {"eng": {"status": "PASSED", "text": text.strip()}}
    if os.name == "nt":
        # Windows GDI+ shapes Arabic text using the installed system font.
        expected = "مرحبا بكم"
        with TemporaryDirectory(dir=CACHE / "smoke") as directory:
            image = Path(directory) / "arabic.png"
            script = (
                "Add-Type -AssemblyName System.Drawing; "
                "$bitmap = [Drawing.Bitmap]::new(430, 130); "
                "$graphics = [Drawing.Graphics]::FromImage($bitmap); "
                "$graphics.Clear([Drawing.Color]::White); "
                "$font = [Drawing.Font]::new('Tahoma', 44); "
                "$graphics.DrawString($env:FEKRY_OCR_TEXT, $font, "
                "[Drawing.Brushes]::Black, [Drawing.PointF]::new(20, 15)); "
                "$bitmap.Save($env:FEKRY_OCR_IMAGE, [Drawing.Imaging.ImageFormat]::Png); "
                "$font.Dispose(); $graphics.Dispose(); $bitmap.Dispose()"
            )
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                env={**os.environ, "FEKRY_OCR_TEXT": expected, "FEKRY_OCR_IMAGE": str(image)},
                check=True,
                capture_output=True,
                timeout=20,
            )
            text = pytesseract.image_to_string(str(image), config="--psm 7", lang="ara", timeout=20)
            normalized = "".join(
                char
                for char in unicodedata.normalize("NFKC", text)
                if unicodedata.category(char) not in {"Mn", "Cf"}
            )
            if " ".join(normalized.split()) != expected:
                raise ValueError(f"Unexpected Arabic smoke text: {text.strip()!r}")
            cases["ara"] = {"status": "PASSED", "text": text.strip()}
    result.update(
        inference="PASSED",
        ocr_samples=cases,
        inference_ms=round((time.perf_counter() - start) * 1000, 2),
        timing_scope="OCR smoke including Arabic sample rendering on Windows",
    )


def run_smoke(entry, result):
    import psutil

    family = entry["family"]
    folder = str(ROOT / entry["local_path"])
    fmt = entry["format"]
    if fmt in {"GGUF", "GGML"}:
        native_smoke(entry, result)
        return
    if family == "ocr":
        ocr_smoke(folder, result)
        return
    import torch
    from transformers import (
        AutoModel,
        AutoModelForCausalLM,
        AutoTokenizer,
        WhisperForConditionalGeneration,
        WhisperProcessor,
    )

    torch.set_num_threads(2)
    common = {"local_files_only": True, "trust_remote_code": False}
    if family == "nlu":
        tok = AutoTokenizer.from_pretrained(folder, **common)
        result["tokenizer"] = "PASSED"
        model = AutoModel.from_pretrained(folder, weights_only=True, **common).eval()
        result["load"] = "PASSED"
        sample = tok("فكرني أذاكر ML بكرة", return_tensors="pt")
        start = time.perf_counter()
        with torch.inference_mode():
            hidden = model(**sample).last_hidden_state
        assert torch.isfinite(hidden).all()
        result.update(inference="PASSED", output_shape=list(hidden.shape))
    elif family == "asr":
        processor = WhisperProcessor.from_pretrained(folder, **common)
        result["processor"] = "PASSED"
        model = WhisperForConditionalGeneration.from_pretrained(folder, **common).eval()
        result["load"] = "PASSED"
        if not SAMPLE.is_file():
            result.update(inference="NOT RUN", detail="Public smoke sample unavailable")
            return
        import soundfile as sf

        waveform, sample_rate = sf.read(SAMPLE, dtype="float32")
        assert sample_rate == 16000 and waveform.ndim == 1
        features = processor(
            waveform, sampling_rate=sample_rate, return_tensors="pt", return_attention_mask=True
        )
        start = time.perf_counter()
        with torch.inference_mode():
            ids = model.generate(**features, max_new_tokens=28, language="en", task="transcribe")
        transcript = processor.batch_decode(ids, skip_special_tokens=True)[0].strip()
        assert transcript
        result.update(
            inference="PASSED",
            output_characters=len(transcript),
            sample="whisper.cpp JFK public demonstration audio; no WER measured",
        )
    else:
        tokenizer = AutoTokenizer.from_pretrained(folder, **common)
        result["tokenizer"] = "PASSED"
        free_memory = psutil.virtual_memory().available
        if free_memory < 1_500_000_000:
            result.update(
                load="BLOCKED",
                inference="NOT RUN",
                available_memory_bytes=free_memory,
                detail="Below conservative 1.5 GB available-RAM threshold for Qwen CPU smoke",
            )
            return
        model = AutoModelForCausalLM.from_pretrained(folder, dtype="auto", **common).eval()
        result["load"] = "PASSED"
        prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": "Say hello in three words."}],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        tokens = tokenizer(prompt, return_tensors="pt")
        start = time.perf_counter()
        with torch.inference_mode():
            ids = model.generate(**tokens, max_new_tokens=8, do_sample=False)
        completion = tokenizer.decode(ids[0][tokens.input_ids.shape[1] :], skip_special_tokens=True)
        assert completion.strip()
        result.update(inference="PASSED", output_characters=len(completion))
    result["inference_ms"] = round((time.perf_counter() - start) * 1000, 2)
    process = psutil.Process()
    result["process_peak_working_set_bytes"] = getattr(process.memory_info(), "peak_wset", None)


def smoke_worker(key, destination):
    entry = next(item for item in read(MODELS, []) if item["key"] == key)
    output = {"load": "NOT RUN", "inference": "NOT RUN"}
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    try:
        run_smoke(entry, output)
    except Exception as error:  # noqa: BLE001 - preserve the offline smoke failure
        output["detail"] = f"{type(error).__name__}: {error}"
        output["inference" if output["load"] == "PASSED" else "load"] = "FAILED"
    write(destination, output)


def validate(ids=(), integrity_only=False):
    entries = read(MODELS, [])
    previous = {row["id"]: row for row in read(OUTPUT, [])}
    results = []
    for entry in entries:
        if ids and not set(ids) & {entry["id"], entry["key"]}:
            if entry["id"] in previous:
                results.append(previous[entry["id"]])
            continue
        result = {
            "id": entry["id"],
            "key": entry["key"],
            "integrity": "NOT RUN",
            "load": "NOT RUN",
            "inference": "NOT RUN",
        }
        if entry["download_status"] == "DOWNLOADED":
            try:
                verify_files(entry)
                result["integrity"] = "PASSED"
            except (ValueError, OSError, struct.error) as error:
                result.update(integrity="FAILED", detail=str(error))
            if result["integrity"] == "PASSED" and not integrity_only:
                receipt = CACHE / "smoke" / f"{entry['key']}.json"
                receipt.unlink(missing_ok=True)
                try:
                    completed = subprocess.run(
                        [
                            sys.executable,
                            str(Path(__file__).resolve()),
                            "--worker",
                            entry["key"],
                            str(receipt),
                        ],
                        timeout=200,
                        cwd=ROOT,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
                    result.update(
                        read(
                            receipt,
                            {"detail": f"Worker exited {completed.returncode} without a result"},
                        )
                    )
                except subprocess.TimeoutExpired:
                    result.update(
                        load="BLOCKED", detail="CPU smoke worker timed out after 200 seconds"
                    )
            entry["validation_status"] = (
                "FAILED"
                if "FAILED" in result.values()
                else "PASSED"
                if result["inference"] == "PASSED"
                else "PARTIAL"
            )
        entry["load_test_status"] = result["load"]
        entry["inference_test_status"] = result["inference"]
        results.append(result)
        print(
            entry["id"],
            {name: result[name] for name in ("integrity", "load", "inference")},
            flush=True,
        )
        write(
            OUTPUT,
            results
            + [
                item
                for item in previous.values()
                if item["id"] not in {row["id"] for row in results}
            ],
        )
    write(OUTPUT, results)
    write(MODELS, entries)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--integrity-only", action="store_true")
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        smoke_worker(args.worker[0], Path(args.worker[1]))
    else:
        raise SystemExit(
            any("FAILED" in row.values() for row in validate(args.ids, args.integrity_only))
        )
