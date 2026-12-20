# FEKRY — Android Personal Assistant for Egyptian Arabic and Arabizi Speakers

**FEKRY** is an ongoing graduation project to build an AI-powered Android personal assistant for Egyptian Arabic and Arabizi speakers.

The [desktop proof of concept](poc/README.md) runs text commands through SQLite and a confirmation gateway with simulated Gmail and Calendar. The [academic results](poc/reports/PoC_Results_Table.md) document the executed checks and desktop AI measurements.

## Project Status
🚧 **Under development** (2026–2027). Features and implementation details will be added.
stay tuned.

## Egyptian speech and dataset engineering

Run these commands from the repository root in PowerShell. The detailed checklist and current measured results are in [STATUS.md](STATUS.md) and the [phase report](reports/final_phase_report.md).

```powershell
./setup.ps1
./run_pipeline.ps1 --stage environment
./run_pipeline.ps1 --profile metadata-only
./run_pipeline.ps1 --profile pilot --max-hours 5 --max-download-gb 5 --seed 42 --resume
./run_pipeline.ps1 --profile standard --max-hours 5 --max-download-gb 5 --seed 42 --resume
./run_pipeline.ps1 --stage preprocess
./run_pipeline.ps1 --stage preprocess --task asr --dataset casablanca
./run_pipeline.ps1 --stage validate
./run_pipeline.ps1 --stage leakage
./run_pipeline.ps1 --stage baseline --task nlu --seed 42 --resume
./run_pipeline.ps1 --stage export --task nlu --seed 42
./run_pipeline.ps1 --stage collection --seed 42
./run_pipeline.ps1 --stage intent-candidates
./run_pipeline.ps1 --stage compare-routing --eval-samples 12 --seed 42
./run_pipeline.ps1 --stage report
```

For the Windows ASR baseline, prepare the pinned Whisper assets and native runner through the existing model setup and run the Egyptian test sample.

```powershell
./scripts/setup_environment.ps1 -CoreOnly
& ./.venv/Scripts/python.exe -m scripts.download_models
& ./.venv/Scripts/python.exe -m scripts.setup_native_smoke whisper_cpp
./run_pipeline.ps1 --stage evaluate --task asr --dataset casablanca --eval-samples 24 --seed 42
& ./.cache/mission-venv/Scripts/python.exe -m scripts.download.verify_integrity
```

Full download requires an explicit dataset and storage budget. Run with `--dry-run` first to inspect the scoped files. Access procedures and licenses are in [dataset documentation](docs/DATASET_DOCUMENTATION.md).

## 👥 Development Team

<p align="center">
<table align="center" style="margin:0 auto; text-align:center;">
<tr>
<th align="center">Data Science and AI Engineer</th>
<th align="center">Team Lead & Data Science and AI Engineer</th>
<th align="center">Software Engineer</th>
</tr>
<tr>

<td align="center"><img src="https://avatars.githubusercontent.com/u/169848479?s=100&v=4" width="100" height="100"><br>Muhammad Ahmad</td>
<td align="center"><img src="https://avatars.githubusercontent.com/u/203319964?s=100&v=4" width="100" height="100"><br>Hossam Nabil</td>
<td align="center"><img src="https://avatars.githubusercontent.com/u/133889737?s=100&v=4" width="100" height="100"><br>Ahmed Wael</td>
</tr>
<tr>

<td align="center">AI Development</td>
<td align="center">AI Development</td>
<td align="center">Android App Development</td>
</tr>
</table>
</p>
 

© 2026 FEKRY.
## Phase 01 AI infrastructure

FEKRY targets local Android inference and orchestration for Egyptian Arabic, English, code-switching and typed Arabizi. The deterministic routing prototype chooses eligible rules, lightweight classifiers, specialized models and local LLM routes. External actions require trusted permission and confirmation after deterministic validation.

- `ml/` contains the decision policies, orchestration and validation code.
- `contracts/` contains language-independent schemas and examples.
- `data/` contains dataset manifests and ten FEKRY-Data collection definitions. FEKRY-Bench is the future independent benchmark.
- `models/` records pinned pretrained artifacts, checksums and smoke validation.
- `experiments/` defines future comparisons and stores Phase 01 verification results.

From `D:\Fekery`, run the following in PowerShell.

```powershell
& ./scripts/setup_environment.ps1
$python = '.\.venv\Scripts\python.exe'
& $python scripts/check_environment.py
& $python scripts/download_datasets.py --list
& $python scripts/download_datasets.py
& $python scripts/validate_datasets.py
& $python scripts/download_models.py
& $python scripts/setup_native_smoke.py
& $python scripts/setup_native_smoke.py tesseract  # Optional on Windows with 7-Zip
& $python scripts/validate_models.py
& $python scripts/validate_contracts.py
& $python -m pytest -v
& $python scripts/verify_setup.py
& $python scripts/generate_setup_report.py
```

See the [setup report](docs/phase01/FINAL_SETUP_REPORT.md), [offline dashboard](docs/phase01/dashboard.html), [dataset access instructions](docs/phase01/04_external_datasets.md) and [architecture](docs/architecture/local_first_ai_architecture.md) for current results. Custom collection, production training, mobile model selection, Android integration and provider execution are future work.
