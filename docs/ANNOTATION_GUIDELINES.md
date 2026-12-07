# Annotation guidelines

Use the [v2 intent taxonomy](../configs/intent_taxonomy_v2.yaml) for candidate expansion. Generate a local review queue with `./run_pipeline.ps1 --stage intent-candidates`. The existing Phase 01 classifiers continue to use the existing labels. Tag all generated candidates as synthetic, pending review and unassigned. New proposed app labels define annotation semantics; implementing those app integrations is outside this phase.

Preserve the exact user message. Store normalized labels separately. Count Unicode character offsets from zero with an exclusive end. Record unresolved values as null, keep an explicit dialogue act, and distinguish clarifications, corrections, cancellation, unknown requests and unsupported capabilities. When a request contains multiple executable steps, annotate each intended action and the compound request. Keep all paraphrases and translations of a scenario together when splitting.

For audio, distinguish verbatim code-switched transcripts, weak machine labels, human references, and translations. Transcribe English words and numbers in context without converting Egyptian vocabulary to MSA. Preserve source group, session and identity labels only when supplied by the publisher or collection team.
