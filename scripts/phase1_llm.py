"""Run local, offline Qwen generation without executing the response."""

import json
import subprocess
import time
from pathlib import Path


def generate(text):
    prompt = f"<|im_start|>user\n{text} /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    exe = next(Path(".cache/smoke/llama-cpp").rglob("llama-completion.exe"))
    model = Path("models/quantized/llm/Qwen3-0.6B-Q4_0.gguf")
    start = time.perf_counter()
    run = subprocess.run(
        [
            str(exe),
            "-m",
            str(model),
            "-p",
            prompt,
            "-n",
            "64",
            "-c",
            "512",
            "-t",
            "4",
            "--temp",
            "0",
            "--no-display-prompt",
            "--no-warmup",
            "-no-cnv",
        ],
        check=False,
        capture_output=True,
        encoding="utf8",
        errors="replace",
        timeout=120,
    )
    if run.returncode:
        raise RuntimeError(run.stderr[-500:])
    answer = run.stdout.strip().split("<|im_end|>")[0]
    if not answer or "<think>" in answer:
        raise ValueError("Empty completion")
    return {"prompt": text, "answer": answer, "cold_seconds": time.perf_counter() - start}


if __name__ == "__main__":
    out = Path("models/trained/phase1")
    out.mkdir(exist_ok=True, parents=True)
    results = [
        generate(t)
        for t in [
            "Write a one sentence email requesting a meeting tomorrow.",
            "اكتب رسالة قصيرة تطلب فيها تأجيل الاجتماع للغد.",
        ]
    ]
    (out / "qwen.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    print(json.dumps(results)[:400])
