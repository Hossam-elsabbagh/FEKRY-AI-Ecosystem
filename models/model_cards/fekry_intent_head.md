# FEKRY intent classification baseline

The multinomial Logistic Regression classifier predicts Phase 01 intents from 12,000 character n-gram TF-IDF features. It was trained on generated FEKRY text under the repository terms. The input supports Egyptian Arabic, English, mixed text, and typed Arabizi. Calibration uses a held-out scenario partition. Routing treats low confidence as a request for clarification.

[Grouped performance and entity results](../../reports/decision_model_evaluation.md) · [ONNX model size and probability parity](../../reports/onnx_parity.json)

The FP32 and INT8 classifier heads run on desktop ONNX Runtime CPU. They require the matching text feature extraction and label order. Physical device RAM and latency are pending. Engineering metrics from generated template groups are insufficient to validate an assistant for real user inputs or external operations.
