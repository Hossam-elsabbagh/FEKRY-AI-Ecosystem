# External datasets

The registries record transfer and inspection status, byte counts, checksums and any local record counts.

- MASSIVE 1.0. The official archive is retained locally. Only English and Arabic locale files and the included license are extracted for this phase. Preserve original partitions and group translated variants by utterance ID across languages.
- ArzEn and ArzEn-ST. Submit the separate [speech access form](https://docs.google.com/forms/d/e/1FAIpQLScqIkpqbPIeoWGiIZ7xXNWh1Z6QITFVcgAHHO6WpuXqsRnUog/viewform) and [translation access form](https://docs.google.com/forms/d/e/1FAIpQLSf83Jw_mGp_ozg_ci8YS1pD_U-du1ijnGTDUX8MQyN2AHHlFA/viewform) with your research affiliation and intended use after reviewing the terms. Place approved files in data/raw/arzen/. ArzEn-ST translations extend the same recordings. Join with utterance identifiers and guard against duplicate recording and speaker leakage.
- ArzEn-MultiGenre 4. Use the published CC BY 4.0 release with preserved row alignment and credit Rania Al-Sabbagh, DOI 10.17632/6k97jty9xg.4. Check rights for third-party material before redistribution.
- NileChat Arabizi-Egypt. All three train shards are local and match the published SHA-256 checksums from the [publisher repository](https://huggingface.co/datasets/UBC-NLP/nilechat-arabizi-egy). The source columns are `id` and `text`. Use it as noncommercial language-adaptation or vocabulary material. It does not supply paired Arabic-script references or FEKRY intent labels.
- ZAEBUC-Spoken. Review the terms and choose the audio or transcript package through the [publisher form](https://docs.google.com/forms/d/e/1FAIpQLSfZpcUOzlnG5Cm8mE3eszAtuIardEUITSAm_PwAXTugwmfpWg/viewform). Optional.
- BOLT. Consult your university library for authorized institutional access to [LDC2017T07](https://catalog.ldc.upenn.edu/LDC2017T07), then follow the LDC agreement for access and storage. Optional.

[Dataset registry](../../data/manifests/dataset_registry.json) · [Statistics](../../data/manifests/dataset_statistics.json)

## Measured local results

MASSIVE 1.0 contains 16,521 inspected records in each extracted locale, with 11,514 train, 2,033 dev and 2,974 test records per locale. ArzEn-MultiGenre yielded 25,556 complete rows and 517 flagged rows across 28 workbooks. The [inspection notes](../dataset_documentation/arzen_multigenre.md) explain the alternative subtitle alignments.

The complete NileChat corpus yielded 571,510 usable train rows and 14 flagged rows across 894,419,599 verified bytes. The [dataset statistics](../../data/manifests/dataset_statistics.json) record per-shard vocabulary size, text lengths, and Arabic-script detection.

The two public LDC XML samples are stored locally under `data/raw/bolt/samples/`. Both parsed as conversation XML. The sample files do not change the access status of the full BOLT corpus.

## Preparing the Drive releases

The publisher archives go under `data/raw/arzen` and `data/raw/zaebuc`. The preparation commands keep the publisher's utterance IDs and splits and write local JSON under `data/processed`.

| Release | Preparation command | Results to open in VS Code |
| --- | --- | --- |
| ArzEn-ST 1.0 | Extract the translations ZIP into `data/raw/arzen`, then run `python -m scripts.prepare_arzen_st` | `data/processed/arzen_st/summary.json` and the three aligned split files |
| ArzEn Speech 1.0 | Run `python -m scripts.prepare_speech_archives arzen` | `data/processed/arzen/summary.json` and `segments.json` |
| ZAEBUC-Spoken 1.0 | Run `python -m scripts.prepare_speech_archives zaebuc` | `data/processed/zaebuc/summary.json` and `segments.json` |

Run the speech commands with `--metadata-only` to build the text and timestamp index from extracted annotations while the audio download is in progress. Check `segment_summary.json` for the number of available recordings before using this index for ASR.

ArzEn-ST reuses ArzEn Speech utterances. Treat the pair as one corpus when checking dataset overlap. ArzEn publisher splits assign speaker-recording IDs, so a WAV can contain multiple splits. Keep the published split in the manifest, and group shared WAV files together for any new session-disjoint evaluation. ZAEBUC-Spoken includes multiple Arabic dialects and English. Use the publisher's annotations and review the selected material before assigning an Egyptian Arabic label.
