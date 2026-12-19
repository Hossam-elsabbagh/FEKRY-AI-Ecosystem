# Source authority and scope

Inspected: repository README; `Documents/06- Initial Design PoC and Work Division (1).docx` (submission 17-Dec-2026), `Documents/M6 digrams/FEKRY_PlantUML_SRS_Aligned.md` (claims alignment to final SRS 07-Dec-2026); earlier proposal DOCX files and market report. The Android directory is empty. No standalone final SRS is present in this checkout; complete approved requirement coverage cannot be certified.

Priority: latest milestone and SRS-aligned architecture over older proposals. Actual FR identifiers below are present in the milestone, but short labels are derived interpretations, not quotations from the final SRS. Exact FR-25–29 assignments are provisional because the milestone groups them.

Discrepancies:

- Older proposal V2 includes a malformed F1 line about always-on/background wake word. Milestone DD-05 commits foreground plus push-to-talk; background is conditional Could Have. No background listening control is presented as ready.
- Earlier proposals consider Kotlin/Compose or Flutter and mention backend/cache approaches. Latest milestone proposes Kotlin/Compose in one on-device app with no FEKRY server or cloud inference. Kotlin mapping is provisional, not an implemented stack.
- User inventory omits Spotify/YouTube; C-10 and UC-09/10 include provider-controlled media handoffs. Added screens, without Spotify voice control or claimed playback success.
- NFR-U06 is explicitly flagged for reconciliation by milestone section 5.2; its actual text is unavailable. Remains unresolved.
- Milestone traceability repeats FR-11–20 and omits individual rows for FR-21–29; component and decision tables supply those references.
- Persistent conversation history is not clearly approved: dialogue/audio/OCR are transient by default. History screens are optional illustrative states, not an approved retention policy.
- Model installation/update delivery, package size and local TTS configuration are not finalized. Their screens are provisional, with no invented device metrics.
- Google availability caching is not confirmed, so offline calendar does not show purportedly current cached data.

No user emotion inference; avatar states communicate system state. OCR is text extraction only. Demo data uses fictional recipients and examples.
