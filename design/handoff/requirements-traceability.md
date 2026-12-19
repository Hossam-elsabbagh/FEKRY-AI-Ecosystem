# Requirements traceability

Actual FR identifiers appear in Milestone 6; descriptions and screen assignments are derived and await the missing final SRS. All statuses below are **simulated local scaffold / Figma uncreated**, not approved requirement completion. Figma node links are unavailable for every row.

| ID | Derived scope | Screen IDs | Flow |
|---|---|---|---|
| FR-01 | Tasks | tasks, task-create, task-edit, task-complete | Voice reminder |
| FR-02 | Reminders | review-pm, reminder-success, reminder-failure | Voice reminder |
| FR-03 | Resolve date/time | clarify, date-time | Voice reminder |
| FR-04 | Availability/calendar read | availability, calendar-offline | Study planning |
| FR-05 | Planning | study-details, study-plan, study-conflict | Study planning |
| FR-06 | Approved calendar writes | study-review, event-review | Study planning |
| FR-07 | Email drafting | email-draft, email-edit, email-formal | Email |
| FR-08 | Approved email send | email-review, email-sent, email-unknown | Email |
| FR-09 | Contextual corrections | study-revised, email-formal | Study planning |
| FR-10 | Internal routing | processing, clarify, unsupported | Voice reminder |
| FR-11 | Compound requests | multi, multi-review, partial | Multi-step request |
| FR-12 | Truthful action status | partial, email-unknown, action-failure | Multi-step request |
| FR-13 | Memory controls | memory-consent, memory-edit, memory-delete | Memory & privacy |
| FR-14 | Preference usage | memory-disabled, study-availability | Memory & privacy |
| FR-15 | Accounts | connections, permission-missing, disconnect | First launch |
| FR-16 | Multilingual input | text, arabizi, bilingual | Bilingual experience |
| FR-17 | Speech input | voice, transcript, no-speech | Voice reminder |
| FR-18 | Foreground wake word | wake-settings, voice | Voice reminder |
| FR-19 | Assistant output | speaking, text | Bilingual experience |
| FR-20 | Selected image OCR | ocr-select, ocr-review, ocr-failure | OCR |
| FR-21 | Local operation | offline, model-status | Offline operation |
| FR-22 | Connectivity gates | calendar-offline, email-offline | Offline operation |
| FR-23 | Wake/input controls | wake-settings, mic-denied | Voice reminder |
| FR-24 | Safe recovery | partial, email-unknown | Multi-step request |
| FR-25 | Media entry points (group mapping) | media, spotify | Media supplementary |
| FR-26 | Spotify handoff (group mapping) | spotify, media-handoff | Media supplementary |
| FR-27 | Video query (group mapping) | youtube | Media supplementary |
| FR-28 | Video selection (group mapping) | youtube, media-handoff | Media supplementary |
| FR-29 | Handoff status (group mapping) | media-handoff, media-failure | Media supplementary |

Security mappings: SEC-01 local-data controls; SEC-02 permissions/scopes; SEC-03 exact-payload approval; SEC-04 local/private credential boundary; SEC-05 stale approval invalidation; SEC-06 opt-in memory and transient inputs; SEC-07 receipts/unknown status/retry; SEC-08 provider-controlled media. These are inferred from milestone component links; exact normative language remains unverified.

NFR-U01–U05: representative typography, direction, 48 dp actions, navigation and recovery. NFR-P01–P07 and device performance: not tested. NFR-U06: unresolved source discrepancy. No inference speed, memory, reminder reliability or user-study results claimed.
