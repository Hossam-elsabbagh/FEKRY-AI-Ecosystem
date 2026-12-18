# Desktop AI evaluation

- **Intent:** 1.000 macro-F1 on 440 synthetic commands. Logistic regression and linear SVM used character n-grams and scenario-group separation. The JSON includes class precision, recall, macro-F1 and confusion matrices.
- **Entities:** 0.230 exact span micro-F1. The runner uses the existing regex baseline.
- **Arabizi:** 76.0% CER across 494 synthetic pairs. Copying input yielded 108.4% CER. The lexical baseline learns aligned equal-length word pairs and preserves numeric tokens.
- **Speech:** 91.3% WER and 53.3% CER on 12 Casablanca clips. The pinned Egyptian Casablanca publisher test data supplied references. Inference ran on CPU using Q5_1 weights and a cold start per clip.
- **Qwen:** 3/3 valid outputs and 1/3 correct intents. Three scripted prompts measure structured-output handling, not generalization. Suggestions have no action authority.

[Full AI metrics](../results/ai_summary.json) · [Model versions](../../configs/models.yaml)
