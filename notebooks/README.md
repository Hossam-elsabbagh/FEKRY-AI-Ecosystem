# FEKRY model notebooks

Open this folder from the FEKRY workspace in VS Code. Select the project's `.venv` Python kernel in the notebook toolbar. The notebooks include saved outputs. Use **Run All** to rerun the examples and refresh displayed metrics from the available local reports.

## Main models

| Notebook | Reused implementation | Output |
| --- | --- | --- |
| [01 ASR — Whisper](01_main_models/01_asr_whisper.ipynb) | [ASR evaluator](../scripts/mission_asr.py) | Scoring example and Speaker 001–003 baseline comparison |
| [02 Intent classification](01_main_models/02_intent_classification.ipynb) | [TF-IDF classifier](../ml/decision_models/text_baseline.py) | Local predictions and logistic regression/SVM metrics |
| [03 Slot extraction](01_main_models/03_slot_extraction.ipynb) | [Span extractor](../ml/decision_models/text_baseline.py) | Offset checks and exact-span F1 |
| [04 Arabizi normalization](01_main_models/04_arabizi_normalization.ipynb) | [Phase One dictionary](../scripts/phase1_baseline.py) | Live examples and recorded exact-match benchmark |
| [05 OCR](01_main_models/05_ocr_tesseract.ipynb) | [Media adapter](../scripts/phase1_media.py) | Recorded Tesseract Arabic and English smoke outputs |
| [06 Wake word](01_main_models/06_wake_word.ipynb) | [Text trigger rule](../scripts/phase1_media.py) | Live decision examples and acoustic evaluation status |
| [07 TTS](01_main_models/07_tts_espeak.ipynb) | [eSpeak NG adapter](../scripts/phase1_media.py) | Recorded generic Arabic synthesis result and Egyptian evaluation status |
| [08 Local LLM](01_main_models/08_local_llm_qwen.ipynb) | [Qwen runner](../scripts/phase1_llm.py) | Recorded comparison against the lightweight and hierarchical routes |
| [09 Acoustic Wake Word pilot](01_main_models/09_wake_word_training_pilot.ipynb) | [Acoustic training and evaluation](../scripts/wake_word_pilot_train.py) | Speaker-disjoint threshold selection and held-out comparison with Whisper Base |

## Decision models

| Notebook | Reused implementation |
| --- | --- |
| [D1 Model Router](02_decision_models/01_d1_model_router.ipynb) | [Route preferences](../ml/decision_models/model_router/__init__.py) |
| [D2 Result Evaluator](02_decision_models/02_d2_result_evaluator.ipynb) | [Result evaluator](../ml/decision_models/result_evaluator/__init__.py) |
| [D3 Dialogue Policy](02_decision_models/03_d3_dialogue_policy.ipynb) | [Interaction selection](../ml/decision_models/dialogue_policy/__init__.py) |
| [D4 Escalation Policy](02_decision_models/04_d4_escalation_policy.ipynb) | [Fallback selection](../ml/decision_models/escalation_policy/__init__.py) |
| [End-to-end routing](03_integration/01_end_to_end_routing.ipynb) | [Orchestrator](../ml/orchestration/pipeline_router.py) and [action validation](../ml/planning/action_validation.py) |

## Where the project files live

| Path | Purpose |
| --- | --- |
| [ml/main_models](../ml/main_models) | Specialized model interfaces |
| [ml/decision_models](../ml/decision_models) | Decision policies and lightweight intent baseline |
| [ml/orchestration](../ml/orchestration) | Pipeline, resource and model selection |
| [scripts](../scripts) | Executable evaluation, data preparation and native smoke entry points |
| [models](../models) | Model registry, available weights and model cards |
| [configs](../configs) and [contracts](../contracts) | Model/routing settings and data interfaces |
| [reports](../reports) | Public aggregate results |
| `datasets/voice_pilot` | Git-ignored local recordings, transcript references and detailed results |

The notebooks use the current Python implementations as their source of truth. Source cells display the relevant functions, and separate cells run examples or read measured results. Live demos and previously saved measurements are labelled in each notebook. The ASR notebook displays aggregate scores only. Running the notebooks does not initiate model training or send external actions.
