# Whisper Tiny and Base Egyptian speech pilot

FEKRY evaluated multilingual Whisper Tiny and Base in Q5_1 format with pinned desktop whisper.cpp tooling. No FEKRY audio was used for model fitting. The project pins code and weight sources and licenses in [models.yaml](../../configs/models.yaml).

[Casablanca Egyptian pilot metrics](../../reports/asr_evaluation.md) include sample count, WER, CER, model sizes, measured CPU inference time, and observed process RSS. The reference selection excludes bracketed non-speech events. The test sample is small and separate from the weak-label training pilot.

Run full Egyptian and code-switched benchmarks and compare original and quantized weights before selecting a deployment checkpoint. Device memory requirements depend on runtime settings. The desktop measurements do not establish an Android minimum.
