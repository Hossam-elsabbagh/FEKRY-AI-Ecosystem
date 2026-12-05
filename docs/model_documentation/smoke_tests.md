# Model smoke validation

Check downloaded bytes and hashes first. Offline workers exercise selected checkpoints one at a time and exit before the next model loads. Smoke tests cover model mechanics and report measured elapsed inference time only for successful runs. The ASR sample comes from the whisper.cpp publisher repository. It exercises decoding without establishing Arabic or FEKRY accuracy. A traineddata check does not establish OCR runtime readiness.

Optional Windows CPU executables and the public smoke sample use the pinned sources and checksums in configs/native_smoke.yaml. Run `python scripts/setup_native_smoke.py` to prepare them in the project cache. The quantized runtimes exercise the GGUF and GGML files offline with bounded samples.

Run `python scripts/setup_native_smoke.py tesseract` to unpack the verified Windows Tesseract executable and DLLs into `.cache/smoke/tesseract/` using an existing 7-Zip installation. The setup uses the release as an archive. Then use `python scripts/validate_models.py M08` for the English and Arabic OCR smoke. It uses the project language data directory through `TESSDATA_PREFIX` in the isolated worker.
