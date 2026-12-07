# Training methodology

Use the validated command fixtures as an engineering baseline and have native Egyptian Arabic annotators review independently authored examples before drawing quality conclusions. The baseline uses character 2–5-gram TF-IDF and compares multinomial logistic regression with a linear SVM. Scenario groups are assigned together. Confidence threshold selection uses validation data only. The test split is read for reporting.

The speech sequence is decoding smoke check, zero-shot Egyptian evaluation, small-data adaptation with weak labels, larger adaptation if validation improves, export, and frozen held-out evaluation. Fine-tuning is pending. For future runs record source revisions, data split, seed, optimizer configuration, elapsed time, resource metrics, and checkpoints. The inspected CPU-only 8 GB host favors bounded CPU evaluation. Keep both originals and derived recordings on D:.

Wake word requires verified Egyptian positive recordings for يا فكري, similar-sounding negatives, and continuous negative audio. TTS requires an approved Egyptian voice with usage rights. Keep synthetic audio separate from human voice measures.
