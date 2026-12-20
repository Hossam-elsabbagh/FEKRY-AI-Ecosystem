# FEKRY Phase One baseline

Base commit 150dbef223ce8ea71ba86a2ac10f54075904066e on feature/phase01-ai-infrastructure. Windows CPU, Python 3.11.18. No private participant recordings were used.

## Findings

| Component | Observed result | Interpretation |
|---|---|---|
| Character TF-IDF with logistic regression and linear SVM | Both 100% accuracy and macro F1 on 1,200 synthetic rows. Both 9/16 on new commands. | Prefer logistic regression for a confidence-bearing preview. Its probabilities need calibration. |
| Exact entity spans | Time 240/240, email 60/60. Date 156 correct of 200 predicted and 180 gold, F1 82.1%. | Development scores after rule refinement. Calendar vocabulary centers on December. Other entity types are outside this baseline. |
| Arabizi dictionary | 18/494 exact sentences, 253 entries | Weak coverage. Keep original input available. The classifier consumes raw text. |
| Tesseract fast | Zero character errors on one English and one Arabic rendered command | Clean Arial only. No photos or handwriting. |
| TTS | eSpeak NG Arabic generated 1.84 seconds in about 101 ms | Generic Arabic voice. Egyptian naturalness is unmeasured. |
| Whisper.cpp Q5_1 | Tiny 100% WER, Base 50% WER on one synthetic four-word utterance | One smoke test. No Speaker 001 estimate. |
| Wake phrase | Base transcript triggered and Tiny missed | Transcript rule only. No acoustic training or false alarm estimate. |
| Qwen3 0.6B Q4_0 | Two cold generations took 2.85 and 2.82 seconds | Both exceed 2 seconds. English exceeded the requested length. Arabic output was incomplete. Keep draft review mandatory. |

Seed 42 splits 300 group IDs by intent into 240 training and 60 held-out groups. Each group keeps its variants together. The 21-class benchmark covers Egyptian Arabic, English, mixed and Arabizi. No exact input overlap. Shared templates and vocabulary limit generalization. The 16 separately authored cases are a diagnostic, too small for model selection. The rules and dictionary were refined after inspecting development results.

## Decision policies

The preview uses the existing D1 resource-aware router, D2 JSON Schema validator and evaluator, D3 interaction policy and D4 fallback selector. The 0.60 threshold is provisional. Only two intents have explicit mandatory slot checks in this preview. It returns recommendations and never executes an action. Fallback selection allows one escalation within 2,000 ms. External generation is measured independently. Tests cover low confidence, invalid schema, missing fields, confirmation, cancellation, routing and budget boundaries. 50 repository tests passed. Ruff passed on changed Python files.

## Reproduction

Apply the patch at the base commit. Run these commands from the repository root in a fresh Windows Python 3.11 environment.

    python -m pip install -r requirements-phase1-windows.txt
    python -m scripts.phase1_baseline
    python -m scripts.phase1_diagnostic
    python -m scripts.phase1_preview "Add a task called algebra review"
    python -m pytest -q

Training writes fitted estimators, split IDs and metrics to models/trained/phase1. Only load trusted joblib files. The review archive includes these artifacts and per-case results. Third-party weights and runtimes are excluded.

For media, use the pinned registry files under configs/models.yaml. Install the optional Hugging Face client for the repository downloader.

    python -m pip install "huggingface-hub>=0.34,<1"
    python scripts/download_models.py tessdata_fast whisper_cpp_q5 qwen3_0_6b_gguf
    python scripts/setup_native_smoke.py llama_cpp
    python -m scripts.phase1_media
    python -m scripts.phase1_llm

The OCR smoke test uses Windows Arial. For a consented private evaluation, run python -m scripts.phase1_media local.json with a JSON array of objects containing wav, reference, language and optional Boolean wake. Use local paths, keep references and predictions private, and include positive and negative clips. The program prints the evaluation to standard output. No recording is uploaded.
