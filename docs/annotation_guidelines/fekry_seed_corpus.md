# FEKRY seed corpus

The release prepares reproducible synthetic text and recording plans for the graduation-project corpus. Review the text with Egyptian Arabic speakers before using it as training supervision. Collect an independently authored and recorded evaluation set before reporting model accuracy.

| Collection | Delivered | Intended use |
| --- | ---: | --- |
| [Commands](../../data/custom/commands/README.md) | 6,000 text records | Intent recognition, entity extraction and rejection of unsupported requests |
| [Arabizi](../../data/custom/arabizi/synthetic.jsonl) | 2,500 paired texts | Egyptian Arabizi normalization with protected English words and preserved numeric values |
| [Dialogue](../../data/custom/dialogue/synthetic.jsonl) | 500 scripted conversations | Missing details, corrections, cancellation, ambiguous references and confirmation |
| [Speech collection](../../data/custom/speech/recording_prompts.jsonl) | 1,800 prompts assigned to 30 placeholder speaker slots | Audio collection with Egyptian Arabic and English text references |
| [Planning](../../data/custom/planning/synthetic.jsonl) | 150 scenarios | Study-plan feasibility under availability, workload, and deadline constraints |
| [Email](../../data/custom/email/synthetic.jsonl) | 200 scenarios | Drafting, editing, and send confirmation with factual constraints |
| [Safety](../../data/custom/safety/synthetic.jsonl) | 120 cases | Expected behavior for permissions, revisions, retries, and ambiguous outcomes |
| [Routing](../../data/custom/routing/synthetic.jsonl) | 6,000 linked rows | Route proposals from the current routing policy. Model results and resource measurements require separate runs. |
| [OCR](../../data/custom/ocr/text_references.jsonl) | 150 references | Text, document categories, and entity spans for later image rendering or collection. Image paths are empty until assets exist. |
| [Wake word](../../data/custom/wakeword/recording_prompts.jsonl) | 1,200 positive prompts and 36 planned negative sessions | Record 40 repetitions per slot and 12 hours of negatives. Apply the same speaker split to all sessions from each participant. |

Commands, Arabizi pairs, and dialogues use 300 generated scenario groups. Variants within a group share the same scenario and are correlated. Each synthetic row remains pending human review with an unassigned model split. Keep all variants, linked pairs, dialogues, and routing rows for a scenario together when preparing splits. Hold out independently produced cases for FEKRY-Bench. Have Egyptian Arabic reviewers author those cases without access to the synthetic templates, then independently verify the labels.

The command distribution is 1,800 Egyptian Arabic, 1,200 English, 1,500 Arabic–English mixed and 1,500 Arabizi. The 20 supported intent types have 280 rows each and the unsupported label has 400. Of the 2,500 Arabizi pairs, 1,500 link to their command rows. The remaining 1,000 add alternate surface forms.

## Recording protocol

Each placeholder speaker slot is assigned 60 prompts. Recruit consenting speakers and assign a distinct anonymized identifier to each slot in private collection records. Preserve the planned speaker and scenario splits. The recording plan assigns 21 speakers to development training, 5 to validation and 4 to test. Keep the speaker assignments separate even when people record together.

Speak naturally rather than forcing a reading of every punctuation mark. For mixed prompts, keep English names and technical terms where natural. Use scripted dialogues as role-play examples and allow interruptions and corrections. Transcribe what was actually said, including code-switches and false starts that affect meaning. Have bilingual reviewers check the Egyptian Arabic and English reference texts against the actual speech.

Record 16 kHz mono PCM WAV per the [speech schema](../../data/custom/speech/schema.json). Populate the real speech manifest with the actual duration, consent reference and session details only after collection. Keep recorded audio and consent documents in access-controlled local storage. The current release contains prompts and draft references and contains zero participant recordings.

Collect extra natural speech until the measured usable duration reaches the 3–6 hour target. Short commands may not reach that duration even if every prompt is recorded. Use a short pilot to estimate recorded duration, check pronunciation variety, and catch mismatched labels before scaling.

## Reproduce

```powershell
& ./.venv/Scripts/python.exe -m scripts.generate_fekry_corpus
& ./.venv/Scripts/python.exe -m scripts.generate_fekry_text
& ./.venv/Scripts/python.exe scripts/validate_contracts.py
& ./.venv/Scripts/python.exe -m pytest -q
```

The [registry](../../data/manifests/custom_dataset_registry.json) lists all prepared files and their counts. The [scenario templates](../../data/custom/command_templates.json) and [slot values](../../data/custom/command_values.json) are the source for regeneration. Apply human edits through a reviewed collection workflow so regenerating the synthetic fixtures preserves the provenance of each set.
