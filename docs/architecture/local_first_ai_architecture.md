# Local-first AI architecture

Phase 01 prepares data, models and contracts on a Windows development machine. The target runtime is Android with local preprocessing, inference, context, planning and validation. Calendar and email providers are future optional network operations after explicit confirmation and permission checks. Treat screenshots, transcripts and generated plans as untrusted inputs.

```mermaid
flowchart TD
 I[Text, audio, image] --> P[Input preprocessing]
 P --> D[Lightweight decision router]
 D --> B[Rules or specialized models]
 D --> C[Local LLM or hybrid pipeline]
 B --> E[Result evaluation]
 C --> E
 E -->|Eligible bounded retry| D
 E -->|Missing or ambiguous data| Q[Clarification]
 E -->|Unsupported| X[Reject]
 E -->|Accept interpretation| V[Deterministic plan validation]
 V --> A[User confirmation where required]
 A --> F[Future app execution]
```
