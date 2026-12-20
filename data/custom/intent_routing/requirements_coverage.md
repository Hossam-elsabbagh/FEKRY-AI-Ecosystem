# FEKRY dataset requirements coverage

| Requirement evidence | Dataset coverage | Implementation boundary |
| --- | --- | --- |
| GP Proposal V2 and the task/reminder action contracts | Task creation, listing and completion, reminders, ambiguous times, contextual corrections and sequential task/reminder requests | Local app execution is planned. The desktop route and validation policies are available. |
| GP Proposal V2 and email action contracts | Draft and send-request labels. Existing FEKRY seed rows include recipient, subject and body spans. A send request carries Gmail permission and confirmation requirements. | The corpus contains no Gmail account data and performs no send operation. Reply, forwarding, search and summarization need further scenarios. |
| GP Proposal V2 and calendar action contracts | Availability and event creation, including missing times and a preview/confirmation policy | Calendar provider execution is planned. Update and reschedule require more scenarios. |
| GP Proposal V2 and study-planning documentation | Study plan requests and linked follow-up actions | The desktop planner prototype is separate from this text benchmark. Evaluation of scheduling feasibility needs structured constraints. |
| Memory and preferences in GP Proposal V2 | Save and retrieve preferences, and disable memory with confirmation in existing seed scenarios | Mobile persistence and consent UI need on-device verification. |
| Existing route and confirmation contracts | Support metadata, policy outcomes for rejection and clarification, context routing, model route candidates, and tool candidates | Runtime memory, availability, offline and permission-denied observations are beyond the supplied examples. |
| User-requested expansion | Music, YouTube, SMS, calls, alarms, forecast and volume intents with unsupported execution labels | The reviewed proposal and desktop evidence do not establish these integrations. |
| Speech, screenshots and local runtime | Text examples can be used for NLU experiments downstream of ASR and OCR | This release supplies no new recordings, OCR images, or Android performance measurements. |

The available project sources were the original proposal, its V2 revision, the market visibility report, the repository architecture, current action contracts, and existing PoC implementation evidence. A separately identified approved final SRS was unavailable in the checkout. Candidate labels in the generation request were treated as training taxonomy inputs where supported by the reviewed scope.
