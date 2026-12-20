# FEKRY dataset engineering

The [mission registry](../configs/dataset_mission.yaml) registers all 17 sources. The [original registry](../configs/datasets.yaml) preserves Phase 01 dataset identifiers and workflows. The [inventory](../reports/dataset_inventory.csv) tracks current source metadata and acquisition status.

```mermaid
flowchart LR
    A[Pinned publisher metadata] --> B[Rights and access review]
    B --> C[Scoped transfer or authorized import]
    C --> D[Immutable local raw files]
    D --> E[Quality and portable manifests]
    E --> F[Training and evaluation partition checks]
    F --> G[Measured baselines]
```

The Egyptian GigaSpeech pilot selects one shard with a fixed seed from each of five consecutive shard ranges. It streams the first valid paired records until each shard reaches its time quota. This provides coverage across the shard index and does not establish population representativeness. It retains the original WAV and JSON bytes, their SHA-256 values, and weak labels. Casablanca and GigaSpeechBench remain evaluation-only. The dataset catalog stores no human speech or publisher text payloads in Git.

## Authorized imports

Obtain release terms through the publisher, then create a local JSONL inventory beside the files. Each record requires `file` (relative path) and `source_id` (an identifier from the release). Optional fields are `sha256`, `text`, `original_split`, `speaker_id`, `conversation_id`, `channel_id`, and `sample_rate`. Preserve source IDs and mark unavailable fields null. For BOLT, use a unique recording-plus-channel ID and preserve original audio and partitions. Keep transcript null when the release supplies none.

```powershell
./run_pipeline.ps1 --stage import-manual --dataset arzen --input D:\authorized\inventory.jsonl --release publisher-release --authorized --dry-run
./run_pipeline.ps1 --stage import-manual --dataset arzen --input D:\authorized\inventory.jsonl --release publisher-release --authorized
```

The importer hashes and copies the original files and leaves task eligibility pending review. The same workflow supports MagicHub, FutureBeeAI, BOLT Speech, and the sources with unresolved upstream rights once the team obtains authorization. For ArzEn, link translations to the same recording identifier instead of importing the same audio twice. The earlier BOLT SMS/chat request covers a different catalog entry.
