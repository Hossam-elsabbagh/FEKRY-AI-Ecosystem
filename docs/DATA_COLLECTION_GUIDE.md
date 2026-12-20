# FEKRY native-speaker collection

Generate the plan with `./run_pipeline.ps1 --stage collection --seed 42`. It writes 10,000 prompts under the private workspace. Reserve 80 speakers for training, 10 for validation, and 10 for testing. Each slot has 40 Egyptian Arabic commands, 20 code-switched commands, 10 English commands, 20 repetitions of يا فكري, and 10 negatives. Five seconds per clip would yield about 13.9 hours. Actual hours are counted from the files.

Recruit consenting adults who speak Egyptian Arabic. Ask speakers to speak naturally and vary the room, distance, microphone and pace. Collect continuous room audio and ordinary speech for false-activation evaluation. Have Egyptian Arabic reviewers check transcripts and labels, especially similar phrases. Keep an independently authored, speaker-disjoint evaluation sample.

## Consent template for the team to review

- **Project and contact**. FEKRY research at Zewail City of Science and Technology. Add the approved responsible investigator and contact.
- **Participation**. Describe the recording procedure, approximate duration, recording conditions and voluntary participation.
- **Use and access**. State who can hear recordings, which research uses are authorized, retention dates, security measures, and whether any release is optional. Record separate permission for public release or recognizable voice synthesis.
- **Withdrawal**. State where participants can request withdrawal and specify any limits approved by the institution.
- **Acknowledgment**. Have each consenting adult confirm the agreed scope. Retain signed consent separately from WAV and annotation files before recording.

## Recording and annotation

Save PCM16 mono WAV at 16 kHz. Use the allocated prompt ID in the filename. Transcribe the words actually spoken and keep code-switches. If a recording contains the wake phrase unintentionally, quarantine it for annotation. Store the private JSONL ledger beside the recordings with `prompt_id`, `audio_path`, `speaker_id`, `session_id`, `consent_ref`, and `text_original`. Keep direct identities and signed consent separate from the ledger. Validate the ledger with `./run_pipeline.ps1 --stage collection-check --input <private-ledger.jsonl> --seed 42`. The earlier 30-speaker recorder remains useful for the preliminary workflow.
