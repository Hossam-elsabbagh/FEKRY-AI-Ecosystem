# Decision model evaluation

| Model | Accuracy | Macro-F1 | Batch ms/row |
| --- | ---: | ---: | ---: |
| logistic_regression | 1.0000 | 1.0000 | 0.1773 |
| linear_svm | 1.0000 | 1.0000 | 0.1509 |

Group split: `{'train': 256, 'validation': 22, 'test': 22}`. Exact regex entity span micro-F1: `0.2296774193548387`.
Synthetic templates and candidate labels are pending review. The classifier result does not establish real-user accuracy.

| Routing path | Intent accuracy | Decision accuracy | Median ms | LLM calls |
| --- | ---: | ---: | ---: | ---: |
| lightweight | 1.000 | 0.417 | 11.76 | 0% |
| llm_only | 0.250 | 0.333 | 6193.02 | 100% |
| hierarchical | 1.000 | 0.417 | 11.76 | 0% |
Desktop simulated decision comparison on a synthetic grouped pilot. LLM times include cold startup. No services execute.

Detailed confusion matrices, language-form scores, confidence coverage, and test counts are in [decision_model_metrics.json](decision_model_metrics.json).
