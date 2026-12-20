# Evaluation methodology

| Component | Measures | Test data |
| --- | --- | --- |
| ASR | Corpus-normalized WER and CER, RTF, latency, memory | Official Egyptian evaluation files with originals preserved |
| Decision models | Accuracy, macro-F1, per-class precision/recall, confidence coverage, exact-span F1 | Scenario-group-disjoint synthetic fixtures for smoke testing, independent annotations for acceptance |
| Wake word | Recall, false rejection, false activation per hour, detection latency | Native speaker positives and long continuous negatives |
| TTS | Human pronunciation, intelligibility, naturalness, file size and RTF | Licensed Egyptian voice with native listeners |
| Routing | Completion, safe failure rate, latency, peak RAM, LLM invocation rate | Same frozen cases and confirmation rules across the three architecture variants |

Academic targets remain WER ≤30% for clean speech, intent macro-F1 ≥85%, wake recall ≥90%, false activations ≤1 per hour, and defined contextual workflow completion ≥80%. Desktop timing does not establish Android performance.

The ASR pilot selects a fixed subset by transcript script so Arabic-only and mixed-script examples can be inspected separately. Script is an imperfect proxy for audible code-switching. Preserve all benchmark partitions, keep test examples outside tuning, and audit canonical audio hashes across observed datasets. Coarse overlap candidates require listening or a more accurate fingerprint. A missing source or speaker ID limits what the split audit can demonstrate.

The [routing pilot](../reports/decision_model_evaluation.md) compares LLM-only, specialist routing, and hierarchical fallback on the same 12 synthetic cases. Run the next comparison on independent annotated scenarios under equivalent resource budgets, including incorrect or stale confirmations. The current hierarchical path never invoked the fallback on the pilot cases.
