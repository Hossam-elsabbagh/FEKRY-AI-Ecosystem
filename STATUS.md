# FEKRY dataset engineering status

Branch `feature/dataset-engineering`. The original Phase 01 checkout and uncommitted contributions were carried forward.

| Phase | Status |
| --- | --- |
| Environment and repository | Windows CPU environment inspected, dedicated environment checked, original model cache reused. See [hardware](reports/hardware_report.md). |
| Dataset registry and source verification | All 17 registered. See [inventory](reports/dataset_inventory.csv), [licenses](reports/dataset_licenses.md), and [access](reports/dataset_access_report.md). |
| Acquisition | GigaSpeech 3 Egyptian pilot, full Egyptian Casablanca and GigaSpeechBench subsets, and the Egyptian voice-command text are verified. See the [download summary](reports/download_summary.json). |
| Audio, text, manifests | Training pilot converted to 16 kHz mono PCM. Raw and normalized text retained. See [statistics](reports/dataset_statistics.md). |
| Leakage and splitting | Canonical audio hashes found zero exact cross-partition duplicates. The waveform follow-up found zero strong matches across 130 coarse candidates. See [audit](reports/dataset_leakage_audit.md). |
| FEKRY collection | Native-speaker prompt plan, consent template, and private ledger validator ready. Recordings and signed consent remain collection-team work. |
| Intent and routing | Existing labels retained for the engineering baseline. V2 annotation candidates generated separately. Confidence-based clarification and simulation are available. |
| Model baselines | Logistic regression, linear SVM, Qwen routing and two Whisper Q5_1 models measured. The Whisper pilots missed the provisional WER target. See [decision results](reports/decision_model_evaluation.md) and [speech results](reports/asr_evaluation.md). |
| Training and independent evaluation | Acoustic fine-tuning, independently authored intent and routing evaluation, and measured TTS and wake-word quality remain open. |
| Mobile | ONNX classifier-head parity checked on desktop. Android preprocessing parity, NNAPI compatibility, and phone performance remain open. |

## Resume

1. Reuse the existing `.cache/mission-venv`, model cache, and raw downloads on D:. Run `./run_pipeline.ps1 --stage report` to refresh the report after new measurements.
2. Obtain authorized ArzEn files and document BOLT Speech institutional eligibility. The earlier BOLT request covers a different text corpus. Follow the [manual import procedure](docs/DATASET_DOCUMENTATION.md).
3. Have native Egyptian Arabic annotators review the commands and collect the speaker-disjoint FEKRY test set using the [collection guide](docs/DATA_COLLECTION_GUIDE.md).
4. Verify and expand ASR evaluation before tuning. Train wake-word and TTS models once eligible data and voice permissions are available. Run all Android performance measurements on a physical device.
