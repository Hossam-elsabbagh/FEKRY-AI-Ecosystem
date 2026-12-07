# Mobile model deployment

| Component | Candidate runtime | Status |
| --- | --- | --- |
| Linear intent classifier | ONNX Runtime Mobile | Dense FP32 and dynamic INT8 head parity measured on desktop. Port and verify the TF-IDF vectorizer before Android use. |
| ASR | whisper.cpp | Q5_1 Tiny and Base assets available locally. Measure selected weights on physical phones. |
| Keyword spotting | LiteRT or a compatible sherpa-onnx model | Evaluate operator and streaming support when a trained model is available. |
| Local LLM | llama.cpp | Treat compact GGUF models as fallback candidates. Benchmark context length, memory, structured output, and latency. |
| TTS | Piper/VITS or an appropriate sherpa-onnx model | Requires confirmation of the Egyptian voice license and speaker permission. |

The exported linear head accepts the 12,000-element TF-IDF vector produced by lowercased character 2–5-grams, the recorded vocabulary and IDF, raw term counts, and L2 normalization. Apply Egyptian NLU normalization before extracting features. Use the exported class order and calibrated decision threshold. Confirm preprocessing and head parity on device before publishing.

Measure cold and warm P50/P95 latency, peak RAM, model size, CPU use and real-time factor on a named device and runtime version. Desktop RSS and cold-start times are reported separately. Compact models can be loaded on demand. Unload idle generation models once Android lifecycle behavior is measured.

[ONNX Runtime Mobile](https://onnxruntime.ai/docs/tutorials/mobile/) · [whisper.cpp](https://github.com/ggml-org/whisper.cpp) · [llama.cpp](https://github.com/ggml-org/llama.cpp) · [LiteRT](https://ai.google.dev/edge/litert) · [sherpa-onnx](https://k2-fsa.github.io/sherpa/onnx/)
