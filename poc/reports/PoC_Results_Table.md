# 6.2 PoC Results

Desktop run of source revision 4840813b1f55321b007c8db1f788c46f5ae7d9c1.

| Metric / Check | Target | Achieved | Met? | Evidence |
| --- | --- | --- | --- | --- |
| Deterministic routing | Match all scenario expectations | 12/12 | Yes | [routing_results.csv](../results/routing_results.csv) |
| Offline persistence and dependent steps | Completed task survives reopen | 1 completed task after reopen | Yes | [cli_smoke.json](../results/cli_smoke.json) |
| Gateway safety and recovery | Match all observed outcomes and call counts | 10/10 | Yes | [safety_results.csv](../results/safety_results.csv) |
| Unauthorized / duplicate provider calls | 0 / 0 | 0 / 0 | Yes | [safety_results.csv](../results/safety_results.csv) |
| Confirmed Gmail fixture | Exactly one simulated provider call | 1 | Yes | [safety_results.csv](../results/safety_results.csv) |
| Automated suite | No failed mandatory tests | 89/89, 0 skipped | Yes | [test_summary.json](../results/test_summary.json) |
| Core desktop PoC coverage | Descriptive measurement | 81.64% line coverage | Not Assessed | [coverage.xml](../results/coverage.xml) |
| Intent classifier | Provisional project target ≥0.85 macro-F1 | 1.000 macro-F1 on 440 synthetic commands | Partly | [decision_model_metrics.json](../results/decision_model_metrics.json) |
| Arabizi normalization | Report held-out CER | 76.0% CER across 494 synthetic pairs | Yes | [ai_summary.json](../results/ai_summary.json) |
| Whisper Base Q5_1 | Provisional clean-speech target ≤30% WER | 91.3% WER and 53.3% CER on 12 Casablanca clips | Not Assessed | [asr_metrics_casablanca.json](../results/asr_metrics_casablanca.json) |
| Qwen structured routing suggestions | Report validity and intent correctness | 3/3 valid outputs and 1/3 correct intents | Yes | [ai_summary.json](../results/ai_summary.json) |
| Android inference | Execute on Android | Unavailable in this environment | Not Assessed | [implementation_status.json](../results/implementation_status.json) |
| Real Gmail and Calendar | Authorized provider validation | Simulated provider tests executed | Not Assessed | [implementation_status.json](../results/implementation_status.json) |

Routing and gateway targets are exact expectations from the predefined desktop scenarios. The ASR pilot was not graded as a clean-speech cohort. Intent results are synthetic. Desktop and simulated results are scoped to the evaluations above.
