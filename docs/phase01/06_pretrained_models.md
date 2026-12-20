# Pretrained models

Pinned publisher revisions and artifact licensing are recorded in the [model registry](../../models/manifests/model_registry.json). Validation is tracked separately in [model validation](../../experiments/results/model_validation.json).

The selected GGUF is Q4_0, the single Q4 variant offered in the requested publisher repository at the pinned revision. The MARBERTv2 publisher makes the model publicly available for scientific use and does not state an explicit weight license in the pinned model card. Verify weight redistribution terms before shipping.

Optional larger candidates are registered for future comparisons. The downloaded encoders are bases for future FEKRY heads. Quantized headers and checksums establish artifact integrity, while native runtime tests require their respective runtime.

The pinned [Tesseract 5.5.3 Windows release](https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.3) was verified against its published SHA-256 and unpacked with 7-Zip into the project cache. The English and Arabic `tessdata_fast` files both passed offline recognition on short generated samples.
