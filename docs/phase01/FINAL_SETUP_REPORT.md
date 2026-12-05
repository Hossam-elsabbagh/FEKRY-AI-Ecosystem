# FEKRY Phase 01 setup report

**PARTIALLY COMPLETED** · [Dashboard](dashboard.html) · [Progress](PROGRESS.md)

FEKRY is an Android personal-assistant research project for Egyptian Arabic, English, code-switching and typed Arabizi. Phase 01 prepares local-first AI components and development assets.

- Workspace · `D:\Fekery`
- Remote · https://github.com/Hossam-elsabbagh/FEKRY-AI-Ecosystem
- Active branch · `feature/phase01-ai-infrastructure`
- Starting commit · `e99def275c921f7efa1661a7120020be4563906c`

## Hardware and Python

Microsoft Windows 11 Home 64-bit build 10.0.26300. CPU 11th Gen Intel(R) Core(TM) i5-1135G7 @ 2.40GHz. GPU Intel(R) Iris(R) Xe Graphics. Installed RAM was 7,991.3 MiB and initial available RAM was 862.6 MiB. The WMI adapter figure for this integrated GPU does not establish dedicated VRAM.

Python 3.11.9 · environment PASSED · CPU tensor test True · CUDA available False · ONNX providers ['AzureExecutionProvider', 'CPUExecutionProvider']. Pip check: No broken requirements found..

<details>
<summary>Installed package versions</summary>

| Package | Installed version |
| --- | --- |
| PyYAML | 6.0.4 |
| accelerate | 1.16.0 |
| datasets | 4.8.5 |
| huggingface-hub | 0.36.2 |
| jiwer | 4.0.0 |
| joblib | 1.6.0 |
| jsonschema | 4.26.0 |
| jupyterlab | 4.6.7 |
| librosa | 0.11.0 |
| matplotlib | 3.11.2 |
| numpy | 2.4.6 |
| onnx | 1.23.2 |
| onnxruntime | 1.32.0 |
| opencv-python-headless | 5.1.0.95 |
| openpyxl | 3.1.5 |
| pandas | 3.1.2 |
| pillow | 13.0.0 |
| psutil | 7.2.2 |
| pyarrow | 26.0.1 |
| pypdf | 7.2.0 |
| pytesseract | 0.3.13 |
| pytest | 9.2.0 |
| pytest-cov | 7.1.0 |
| rapidfuzz | 3.14.7 |
| regex | 2026.12.2 |
| requests | 2.34.2 |
| ruff | 0.17.6 |
| safetensors | 0.8.0 |
| scikit-learn | 1.9.1 |
| scipy | 1.17.1 |
| seaborn | 0.13.2 |
| sentencepiece | 0.2.3 |
| soundfile | 0.14.0 |
| tokenizers | 0.22.2 |
| torch | 2.15.0+cpu |
| tqdm | 4.70.1 |
| transformers | 4.57.6 |

[Full reproducible Windows CPU dependency manifest](../../experiments/results/requirements-windows-cpu.lock.txt)

</details>

## Architecture and contracts

[Architecture](../architecture/local_first_ai_architecture.md) · [Routing](../architecture/intelligent_model_routing.md) · [Contracts](07_ai_contracts.md).

The Python prototype routes by modality, capabilities and memory, checks candidate output, and bounds escalation. Action validation uses trusted host permissions and approval for the current revision and parameters. Shared contracts status is PASSED. The proposal’s hosted backend architecture is superseded for internal inference by the Android local-first target. Provider calls and Android runtime integration remain future work.

## External datasets

| ID | Dataset | Acquisition | Revision | License | Size | Valid records | Inspection | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DS-01 | MASSIVE | DOWNLOADED | 1.0 | CC BY 4.0 | 37.7 MiB | 33042 | INSPECTED | PASSED |
| DS-02 | ArzEn / ArzEn-ST | BLOCKED | ArzEn Speech (2020) / ArzEn-ST (2022) | CC BY-SA 4.0 | 0.0 MiB | — | NOT INSPECTED | NOT RUN |
| DS-03 | ArzEn-MultiGenre | DOWNLOADED | 4 | CC BY 4.0 | 2.1 MiB | 25556 | INSPECTED WITH FLAGS | PASSED |
| DS-04 | NileChat Arabizi-Egypt | BLOCKED | 6d32974953e55eacc3f010b19533f01b9aa0ce50 | CC BY-NC 4.0 | 0.0 MiB | — | NOT INSPECTED | NOT RUN |
| DS-05 | ZAEBUC-Spoken | BLOCKED | ZAEBUC-Spoken (2024) | CC BY-NC-SA 4.0 | 0.0 MiB | — | NOT INSPECTED | NOT RUN |
| DS-06 | BOLT Egyptian Arabic SMS/Chat and Transliteration | BLOCKED | LDC2017T07 | LDC User Agreement | 0.0 MiB | — | NOT INSPECTED | NOT RUN |

| Dataset | Files | Valid | Flagged / invalid |
| --- | --- | --- | --- |
| DS-01 | 4 | 33042 | 0 |
| DS-02 | 0 | — | — |
| DS-03 | 28 | 25556 | 517 |
| DS-04 | 0 | — | — |
| DS-05 | 0 | — | — |
| DS-06 | 0 | — | — |

ArzEn-MultiGenre counts are observed rows across all published workbooks, including alternative subtitle alignments. Missing pairs are flagged. MASSIVE counts cover the two extracted locales and preserve publisher partitions. See [access instructions](04_external_datasets.md), [dataset registry](../../data/manifests/dataset_registry.json) and [dataset statistics](../../data/manifests/dataset_statistics.json).

## Custom datasets

| Collection | Future target | Synthetic examples |
| --- | --- | --- |
| [FEKRY-Commands](../../data/custom/commands/schema.json) | 6,000 commands | 1 |
| [FEKRY-Arabizi](../../data/custom/arabizi/schema.json) | 2,500 pairs | 3 |
| [FEKRY-Dialogue](../../data/custom/dialogue/schema.json) | 500 conversations | 1 |
| [FEKRY-Speech](../../data/custom/speech/schema.json) | 3–6 hours | 0 |
| [FEKRY-WakeWord](../../data/custom/wakeword/schema.json) | 1,200 positives and 12 hours of negatives | 0 |
| [FEKRY-OCR](../../data/custom/ocr/schema.json) | 150 images | 0 |
| [FEKRY-Planning](../../data/custom/planning/schema.json) | 150 scenarios | 1 |
| [FEKRY-Email](../../data/custom/email/schema.json) | 200 scenarios | 1 |
| [FEKRY-Safety](../../data/custom/safety/schema.json) | 100+ cases | 1 |
| [FEKRY-Routing](../../data/custom/routing/schema.json) | Approximately 6,000 linked examples | 1 |

The ten schemas support future collection. Synthetic examples are illustrative and pending human review. Speech, wake word and OCR sample files await authorized media. [Split rules](../annotation_guidelines/splitting.md).

## Pretrained models

| ID | Model | Acquisition | Revision | License | Format | Size | Integrity | Load | Inference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M01 | Multilingual DistilBERT | DOWNLOADED | 45c032ab32cc946ad88a166f7cb282f58c753c2e | Apache-2.0 | safetensors | 519.5 MiB | PASSED | PASSED | PASSED |
| M02 | MARBERTv2 | DOWNLOADED | fe88db9db8ccdb0c4e1627495f405c44a5f89066 | — | pytorch | 624.9 MiB | PASSED | PASSED | PASSED |
| M03 | Whisper Tiny multilingual | DOWNLOADED | 169d4a4341b33bc18d8881c4b69c2e104e1cc0af | Apache-2.0 | safetensors | 148.3 MiB | PASSED | PASSED | PASSED |
| M04 | Whisper Base multilingual | DOWNLOADED | e37978b90ca9030d5170a5c07aadb050351a65bb | Apache-2.0 | safetensors | 281.1 MiB | PASSED | PASSED | PASSED |
| M05 | Qwen3-0.6B | DOWNLOADED | c1899de289a04d12100db370d81485cdf75e47ca | Apache-2.0 | safetensors | 1,448.8 MiB | PASSED | PASSED | PASSED |
| M06 | Qwen3-0.6B GGUF | DOWNLOADED | afe8ad3577aa22500b3cd1c880f153b3b0e1cae8 | Apache-2.0 | GGUF | 409.1 MiB | PASSED | PASSED | PASSED |
| M07 | Whisper Tiny and Base Q5_1 | DOWNLOADED | 5359861c739e955e79d9a303bcbc70fb988958b1 | MIT | GGML | 87.6 MiB | PASSED | PASSED | PASSED |
| M08 | Tesseract Arabic and English fast data | DOWNLOADED | 87416418657359cb625c412a48b6e1d6d41c29bd | Apache-2.0 | traineddata | 5.3 MiB | PASSED | PASSED | PASSED |
| M09 | Qwen3-1.7B | NOT STARTED | 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e | Apache-2.0 | safetensors | 0.0 MiB | NOT RUN | NOT RUN | NOT RUN |
| M10 | NileChat-3B | BLOCKED | af10fe47f6fb389097fba9904c9892ba65a5854b | Qwen Research License (publisher tag: qwen-research) | safetensors | 0.0 MiB | NOT RUN | NOT RUN | NOT RUN |
| M11 | Whisper Small multilingual | NOT STARTED | 973afd24965f72e36ca33b3055d56a652f456b4d | Apache-2.0 | safetensors | 0.0 MiB | NOT RUN | NOT RUN | NOT RUN |

| Model | Offline load | Inference | Elapsed ms | Peak working set | Detail |
| --- | --- | --- | --- | --- | --- |
| M01 | PASSED | PASSED | 165.78 | 611.7 MiB | — |
| M02 | PASSED | PASSED | 178.9 | 1,071.7 MiB | — |
| M03 | PASSED | PASSED | 1065.61 | 625.9 MiB | — |
| M04 | PASSED | PASSED | 1877.41 | 772.6 MiB | — |
| M05 | PASSED | PASSED | 2006.89 | 1,601.2 MiB | — |
| M06 | PASSED | PASSED | 1133.95 | — | — |
| M07 | PASSED | PASSED | 3766.51 | — | — |
| M08 | PASSED | PASSED | 1267.44 | — | — |
| M09 | NOT RUN | NOT RUN | — | — | — |
| M10 | NOT RUN | NOT RUN | — | — | — |
| M11 | NOT RUN | NOT RUN | — | — | — |

Model integrity records and smoke checks are available in the [registry](../../models/manifests/model_registry.json) and [validation JSON](../../experiments/results/model_validation.json). Elapsed times are Windows smoke measurements. Native subprocess timings include model loading. Production scores, mobile latency and comparative memory are unknown.

## Tests, experiments and disk

Automated tests: 46 passed, 0 failed, 0 errors, 0 skipped. [Test results](../../experiments/results/test_results.json). The eight [research experiment definitions](08_experimentation_setup.md) are configured with NOT RUN results.

The workspace contained 5,686.1 MiB of logical file contents with 782.4 MiB free on D: at verification.

| Directory | Logical contents |
| --- | --- |
| ml | 0.0 MiB |
| data | 62.7 MiB |
| models | 3,524.7 MiB |
| contracts | 0.0 MiB |
| configs | 0.0 MiB |
| scripts | 0.1 MiB |
| experiments | 0.0 MiB |
| docs | 0.1 MiB |
| tests | 0.1 MiB |
| .venv | 1,842.5 MiB |
| .cache | 249.8 MiB |
| .git | 0.9 MiB |
| .github | 0.0 MiB |
| .vscode | 0.0 MiB |

## Setup issues resolved

The public bulk ZIP for ArzEn-MultiGenre returned HTTP 403. The individual publisher downloads were available and verified. Early overlapping acquisition attempts caused a Windows sharing error and incomplete registry metadata. Sequential retries recovered the completed downloads. The acquisition code now takes a per-registry lock, writes normalized pending entries, and retries transient Windows rename failures. A dataset validator wrote its result over the extracted MASSIVE license. The original license was restored byte-for-byte from the verified archive, the write path was corrected, and a repeated-validation regression test now checks that extraction remains unchanged. Fixture failures in entity offsets and the mocked HTTP context manager were also corrected and rerun.

## Remaining dependencies and limitations

- **DS-02** · Publisher registration forms require personal details and license acceptance
- **DS-04** · Hugging Face gated, requires personally authorized access
- **DS-05** · Publisher registration and agreement
- **DS-06** · Authorized institutional LDC access required
- **M10** · Hugging Face gated, review publisher terms and request approved access

Additional future work includes paired corpus review, contributor collection, research experiments, model training, on-device benchmarking, Android integration, and Calendar and Gmail execution.

## Git review

Review status PASSED. Checked changed and untracked file scope, size, credential patterns, tracked artifact paths and diff whitespace.

<details>
<summary>Files prepared for review</summary>

- `.env.example`
- `.github/workflows/ai-tests.yml`
- `.gitignore`
- `.vscode/extensions.json`
- `.vscode/settings.json`
- `.vscode/tasks.json`
- `README.md`
- `configs/datasets.yaml`
- `configs/environment.yaml`
- `configs/evaluation.yaml`
- `configs/massive_intent_mapping.json`
- `configs/models.yaml`
- `configs/native_smoke.yaml`
- `configs/routing.yaml`
- `contracts/.gitkeep`
- `contracts/action_plan.schema.json`
- `contracts/action_requirements.json`
- `contracts/action_requirements.schema.json`
- `contracts/dialogue_acts.json`
- `contracts/dialogue_acts.schema.json`
- `contracts/dialogue_state.schema.json`
- `contracts/entities.json`
- `contracts/entities.schema.json`
- `contracts/entity_annotation.schema.json`
- `contracts/examples/action_plan.invalid.json`
- `contracts/examples/action_plan.valid.json`
- `contracts/examples/routing_input.invalid.json`
- `contracts/examples/routing_input.valid.json`
- `contracts/examples/routing_output.invalid.json`
- `contracts/examples/routing_output.valid.json`
- `contracts/intents.json`
- `contracts/intents.schema.json`
- `contracts/missing_information.schema.json`
- `contracts/model_metadata.schema.json`
- `contracts/model_routes.json`
- `contracts/model_routes.schema.json`
- `contracts/nlu_input.schema.json`
- `contracts/nlu_output.schema.json`
- `contracts/routing_input.schema.json`
- `contracts/routing_output.schema.json`
- `data/README.md`
- `data/annotations/.gitkeep`
- `data/custom/arabizi/README.md`
- `data/custom/arabizi/annotation_guidelines.md`
- `data/custom/arabizi/collection_plan.md`
- `data/custom/arabizi/dataset_card.md`
- `data/custom/arabizi/samples.jsonl`
- `data/custom/arabizi/schema.json`
- `data/custom/commands/README.md`
- `data/custom/commands/annotation_guidelines.md`
- `data/custom/commands/collection_plan.md`
- `data/custom/commands/dataset_card.md`
- `data/custom/commands/samples.jsonl`
- `data/custom/commands/schema.json`
- `data/custom/dialogue/README.md`
- `data/custom/dialogue/annotation_guidelines.md`
- `data/custom/dialogue/collection_plan.md`
- `data/custom/dialogue/dataset_card.md`
- `data/custom/dialogue/samples.jsonl`
- `data/custom/dialogue/schema.json`
- `data/custom/email/README.md`
- `data/custom/email/annotation_guidelines.md`
- `data/custom/email/collection_plan.md`
- `data/custom/email/dataset_card.md`
- `data/custom/email/samples.jsonl`
- `data/custom/email/schema.json`
- `data/custom/ocr/README.md`
- `data/custom/ocr/annotation_guidelines.md`
- `data/custom/ocr/collection_plan.md`
- `data/custom/ocr/dataset_card.md`
- `data/custom/ocr/samples.jsonl`
- `data/custom/ocr/schema.json`
- `data/custom/planning/README.md`
- `data/custom/planning/annotation_guidelines.md`
- `data/custom/planning/collection_plan.md`
- `data/custom/planning/dataset_card.md`
- `data/custom/planning/samples.jsonl`
- `data/custom/planning/schema.json`
- `data/custom/routing/README.md`
- `data/custom/routing/annotation_guidelines.md`
- `data/custom/routing/collection_plan.md`
- `data/custom/routing/dataset_card.md`
- `data/custom/routing/samples.jsonl`
- `data/custom/routing/schema.json`
- `data/custom/safety/README.md`
- `data/custom/safety/annotation_guidelines.md`
- `data/custom/safety/collection_plan.md`
- `data/custom/safety/dataset_card.md`
- `data/custom/safety/samples.jsonl`
- `data/custom/safety/schema.json`
- `data/custom/speech/README.md`
- `data/custom/speech/annotation_guidelines.md`
- `data/custom/speech/collection_plan.md`
- `data/custom/speech/dataset_card.md`
- `data/custom/speech/samples.jsonl`
- `data/custom/speech/schema.json`
- `data/custom/wakeword/README.md`
- `data/custom/wakeword/annotation_guidelines.md`
- `data/custom/wakeword/collection_plan.md`
- `data/custom/wakeword/dataset_card.md`
- `data/custom/wakeword/samples.jsonl`
- `data/custom/wakeword/schema.json`
- `data/manifests/.gitkeep`
- `data/manifests/audio_manifest.schema.json`
- `data/manifests/custom_dataset_registry.json`
- `data/manifests/dataset_registry.json`
- `data/manifests/dataset_statistics.json`
- `data/manifests/download_status.json`
- `data/manifests/parallel_manifest.schema.json`
- `data/processed/.gitkeep`
- `data/raw/arzen/.gitkeep`
- `data/raw/arzen_multigenre/.gitkeep`
- `data/raw/bolt/.gitkeep`
- `data/raw/massive/.gitkeep`
- `data/raw/nilechat/.gitkeep`
- `data/raw/zaebuc/.gitkeep`
- `data/splits/.gitkeep`
- `docs/annotation_guidelines/.gitkeep`
- `docs/annotation_guidelines/splitting.md`
- `docs/architecture/.gitkeep`
- `docs/architecture/intelligent_model_routing.md`
- `docs/architecture/local_first_ai_architecture.md`
- `docs/architecture/model_selection_strategy.md`
- `docs/dataset_documentation/.gitkeep`
- `docs/dataset_documentation/arzen_multigenre.md`
- `docs/dataset_documentation/arzen_speech.md`
- `docs/dataset_documentation/massive.md`
- `docs/model_documentation/.gitkeep`
- `docs/model_documentation/smoke_tests.md`
- `docs/phase01/00_environment_inspection.md`
- `docs/phase01/01_repository_setup.md`
- `docs/phase01/02_python_environment.md`
- `docs/phase01/03_ai_architecture.md`
- `docs/phase01/04_external_datasets.md`
- `docs/phase01/05_custom_datasets.md`
- `docs/phase01/06_pretrained_models.md`
- `docs/phase01/07_ai_contracts.md`
- `docs/phase01/08_experimentation_setup.md`
- `docs/phase01/09_git_and_security.md`
- `docs/phase01/10_testing_and_verification.md`
- `docs/phase01/11_git_review.md`
- `docs/phase01/FINAL_SETUP_REPORT.md`
- `docs/phase01/PROGRESS.md`
- `docs/phase01/dashboard.html`
- `experiments/README.md`
- `experiments/configurations/.gitkeep`
- `experiments/configurations/E01.yaml`
- `experiments/configurations/E02.yaml`
- `experiments/configurations/E03.yaml`
- `experiments/configurations/E04.yaml`
- `experiments/configurations/E05.yaml`
- `experiments/configurations/E06.yaml`
- `experiments/configurations/E07.yaml`
- `experiments/configurations/E08.yaml`
- `experiments/configurations/dialogue_policy.yaml`
- `experiments/configurations/intent_baselines.yaml`
- `experiments/configurations/routing_baselines.yaml`
- `experiments/logs/.gitkeep`
- `experiments/model_routing/.gitkeep`
- `experiments/notebooks/.gitkeep`
- `experiments/reports/.gitkeep`
- `experiments/results/E01.json`
- `experiments/results/E02.json`
- `experiments/results/E03.json`
- `experiments/results/E04.json`
- `experiments/results/E05.json`
- `experiments/results/E06.json`
- `experiments/results/E07.json`
- `experiments/results/E08.json`
- `experiments/results/contract_validation.json`
- `experiments/results/environment_validation.json`
- `experiments/results/git_review.json`
- `experiments/results/hardware_profile.json`
- `experiments/results/massive_statistics.json`
- `experiments/results/model_validation.json`
- `experiments/results/requirements-windows-cpu.lock.txt`
- `experiments/results/setup_validation.json`
- `experiments/results/stage_progress.json`
- `experiments/results/test_results.json`
- `ml/README.md`
- `ml/__init__.py`
- `ml/context_management/__init__.py`
- `ml/decision_models/README.md`
- `ml/decision_models/__init__.py`
- `ml/decision_models/dialogue_policy/__init__.py`
- `ml/decision_models/escalation_policy/__init__.py`
- `ml/decision_models/model_router/__init__.py`
- `ml/decision_models/result_evaluator/__init__.py`
- `ml/evaluation/__init__.py`
- `ml/export/__init__.py`
- `ml/llm/README.md`
- `ml/llm/__init__.py`
- `ml/llm/complex_requests/__init__.py`
- `ml/llm/email_generation/__init__.py`
- `ml/llm/structured_extraction/__init__.py`
- `ml/main_models/README.md`
- `ml/main_models/__init__.py`
- `ml/main_models/arabizi_normalization/__init__.py`
- `ml/main_models/asr/__init__.py`
- `ml/main_models/intent_classification/__init__.py`
- `ml/main_models/ocr/__init__.py`
- `ml/main_models/slot_extraction/__init__.py`
- `ml/main_models/tts/__init__.py`
- `ml/main_models/wakeword/__init__.py`
- `ml/orchestration/__init__.py`
- `ml/orchestration/model_manager.py`
- `ml/orchestration/pipeline_router.py`
- `ml/orchestration/resource_manager.py`
- `ml/planning/__init__.py`
- `ml/planning/action_validation.py`
- `ml/preprocessing/__init__.py`
- `ml/preprocessing/arabizi/__init__.py`
- `ml/preprocessing/audio/__init__.py`
- `ml/preprocessing/images/__init__.py`
- `ml/preprocessing/text/__init__.py`
- `models/README.md`
- `models/decision_models/.gitkeep`
- `models/exported/gguf/.gitkeep`
- `models/exported/onnx/.gitkeep`
- `models/manifests/.gitkeep`
- `models/manifests/download_status.json`
- `models/manifests/model_registry.json`
- `models/model_cards/.gitkeep`
- `models/model_cards/README.md`
- `models/pretrained/asr/.gitkeep`
- `models/pretrained/llm/.gitkeep`
- `models/pretrained/nlu/.gitkeep`
- `models/pretrained/ocr/.gitkeep`
- `models/quantized/asr/.gitkeep`
- `models/quantized/llm/.gitkeep`
- `models/trained/.gitkeep`
- `pyproject.toml`
- `requirements-ci.txt`
- `requirements-dev.txt`
- `requirements-ml.txt`
- `requirements-speech.txt`
- `requirements.txt`
- `scripts/__init__.py`
- `scripts/acquisition.py`
- `scripts/check_environment.py`
- `scripts/common.py`
- `scripts/dataset_statistics.py`
- `scripts/download_datasets.py`
- `scripts/download_models.py`
- `scripts/generate_setup_report.py`
- `scripts/inspect_datasets.py`
- `scripts/report_style.css`
- `scripts/review_git.py`
- `scripts/setup_environment.ps1`
- `scripts/setup_native_smoke.py`
- `scripts/validate_contracts.py`
- `scripts/validate_datasets.py`
- `scripts/validate_models.py`
- `scripts/verify_setup.py`
- `tests/README.md`
- `tests/contracts/.gitkeep`
- `tests/contracts/test_contracts.py`
- `tests/data/.gitkeep`
- `tests/data/test_acquisition.py`
- `tests/data/test_dataset_validation.py`
- `tests/models/.gitkeep`
- `tests/models/test_registry.py`
- `tests/routing/.gitkeep`
- `tests/routing/test_pipeline.py`
- `tests/unit/.gitkeep`

</details>

Suggested commit message: `feat(ai): initialize FEKRY Phase 01 AI infrastructure`

## Reproduce

See the [PowerShell commands in the README](../../README.md#phase-01-ai-infrastructure).
Run the environment setup, dataset download and inspection, model acquisition and validation, then setup verification. Regenerate this page using `python scripts/generate_setup_report.py` from the project environment.
