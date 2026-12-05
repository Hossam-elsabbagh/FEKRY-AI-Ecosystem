# External datasets

The registries record transfer and inspection status, byte counts, checksums and any local record counts.

- MASSIVE 1.0. The official archive is retained locally. Only English and Arabic locale files and the included license are extracted for this phase. Preserve original partitions and group translated variants by utterance ID across languages.
- ArzEn and ArzEn-ST. Submit the separate [speech access form](https://docs.google.com/forms/d/e/1FAIpQLScqIkpqbPIeoWGiIZ7xXNWh1Z6QITFVcgAHHO6WpuXqsRnUog/viewform) and [translation access form](https://docs.google.com/forms/d/e/1FAIpQLSf83Jw_mGp_ozg_ci8YS1pD_U-du1ijnGTDUX8MQyN2AHHlFA/viewform) with your research affiliation and intended use after reviewing the terms. Place approved files in data/raw/arzen/. ArzEn-ST translations extend the same recordings. Join with utterance identifiers and guard against duplicate recording and speaker leakage.
- ArzEn-MultiGenre 4. Use the published CC BY 4.0 release with preserved row alignment and credit Rania Al-Sabbagh, DOI 10.17632/6k97jty9xg.4. Check rights for third-party material before redistribution.
- NileChat Arabizi-Egypt. Sign in to the [publisher repository](https://huggingface.co/datasets/UBC-NLP/nilechat-arabizi-egy), review the noncommercial terms, request access and supply an authorized local Hugging Face token before running the dataset downloader with DS-04. Publisher metadata lists id and text. Parallel Arabic-script references have not been verified locally.
- ZAEBUC-Spoken. Review the terms and choose the audio or transcript package through the [publisher form](https://docs.google.com/forms/d/e/1FAIpQLSfZpcUOzlnG5Cm8mE3eszAtuIardEUITSAm_PwAXTugwmfpWg/viewform). Optional.
- BOLT. Consult your university library for authorized institutional access to [LDC2017T07](https://catalog.ldc.upenn.edu/LDC2017T07), then follow the LDC agreement for access and storage. Optional.

[Dataset registry](../../data/manifests/dataset_registry.json) · [Statistics](../../data/manifests/dataset_statistics.json)

## Measured local results

MASSIVE 1.0 contains 16,521 inspected records in each extracted locale, with 11,514 train, 2,033 dev and 2,974 test records per locale. ArzEn-MultiGenre yielded 25,556 complete rows and 517 flagged rows across 28 workbooks. The [inspection notes](../dataset_documentation/arzen_multigenre.md) explain the alternative subtitle alignments.
