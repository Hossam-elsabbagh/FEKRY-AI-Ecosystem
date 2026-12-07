# Audio and text preprocessing

Training audio is converted to 16 kHz mono PCM16. Source WAVs and evaluation containers are retained unchanged.
The manifest records decode errors, out-of-range duration, clipping, insufficient energy, and mismatch between audio and metadata durations. Activity is an energy heuristic. The lower energy percentile is a noise proxy.
Policies preserve the original transcript alongside the normalized form. Semantic alignment and acoustic noise grading require sampled human review.

See [measured counts](dataset_statistics.md) and [configuration](../configs/training.yaml).
