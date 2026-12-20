# FEKRY 30,000-example synthetic benchmark

Build from the repository root with Python 3.11 and the project environment. The builder uses PyArrow and jsonschema.

```powershell
.venv/Scripts/python.exe -m scripts.build_intent_routing_dataset
.venv/Scripts/python.exe -m pytest tests/data/test_intent_routing_dataset.py -q
```

Open `data/processed/intent_routing_v1/dataset_dashboard.html` in a browser. JSONL is the canonical format. The CSV and Parquet exports preserve nested fields as JSON strings. Decode those columns before training, or load JSONL directly with a JSON dataset loader. Each derived view retains the canonical ID and split. The entity view uses Python Unicode code-point offsets into the original text. The Arabizi view has synthetic Arabic-script semantic counterparts where the generator produced a matching scenario and complexity.

The accepted-generation checkpoint is reused when the authored inputs and builder are unchanged. A complete release build produces the canonical records, split files, derived task views, validation summaries, annotation schema, review queue, and offline dashboard without an external service. Generated results stay in the existing processed-data location. GitHub carries the compressed Parquet release, authored inputs and verification summaries.

## Feature and route definitions

- The feature registry uses the current GP Proposal V2, market visibility report, action requirements and inspected desktop PoC as evidence. A separately identified approved final SRS was unavailable in the checkout. Gmail, calendar, reminders, tasks and memory use the behavior agreed in the proposals and action schemas where applicable. Android and provider execution remain planned.
- YouTube, Spotify, SMS, phone, alarms, weather, and device control are negative examples for current execution. The intent describes the request while the route identifies the expected rejection. The classifier can distinguish these categories without enabling them.
- The builder reuses the repository's route preferences. Clarification, unsupported and context labels represent policy outcomes. A model route candidate is not a runtime decision, which also depends on eligibility and availability. Calendar confirmation and external access are represented separately from intent.
- The first release focuses on one primary intent per feature family and selected multi-intent combinations. Additional actions such as email replies, contact updates, repeat timers, authorization-denied states, offline fallbacks and broader conversation acts need separate scenario coverage before relying on the benchmark for those features.

## Sources

The 30,000 records are controlled synthetic examples. The authored scenario pack uses the existing FEKRY command vocabulary and hand-built category vocabulary. Existing synthetic FEKRY command examples are reused in the training partition with source IDs and policy labels derived from the action requirements. The build reads no licensed corpus records, user conversations, private recordings, or applicant details. The three language-specific renderers and English renderer are independently phrased but share controlled scenarios where appropriate. No example was represented as human authored or reviewed.

## Validation and limitations

The split algorithm stratifies category, language and split quotas in blocks, hashes scenario keys to partitions and keeps template families and complete context prompts within a partition. It checks text, conservative normalized fingerprints, exact entity spans, schema, script, routing constraints, and export parity. The near-duplicate analysis uses normalization and shared single-character-deletion keys. This is a narrow character-level test. It does not detect all paraphrases, broader semantic overlap or known dataset contamination. The corpora share deliberately reusable slot vocabularies, and there are only three authored main templates per category-language pair. Absolute dates and synthetic scenarios recur frequently within each family.

The test split is a **synthetic development benchmark**. Before production training, expand scenario and intent coverage, run embedding-based cross-corpus leakage analysis, have Egyptian speakers review language and labels, and collect an independent natural-language benchmark. Make comparisons by category and language so the high number of unsupported requests cannot inflate aggregate accuracy. Neither model accuracy nor human evaluation is claimed.

## Human evaluation

Give independent Egyptian participants goals in their preferred script without showing the synthetic phrasings. Keep anonymous participant and session references, with consent managed separately. Record the first natural phrasing and any follow-up. Annotate the user's goal independently from app support, confirm entity spans against raw text, mark missing information, and distinguish Egyptian Arabic, Arabizi, code-switching, and English based on the complete request. Have two reviewers check a pilot subset, resolve disagreements, and group subsequent revisions by participant scenario. Keep this collection outside synthetic training and model selection.
