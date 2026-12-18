# FEKRY local AI architecture

The Android target keeps inference and action validation on-device. The engineering pipeline runs on the desktop and produces separately versioned artifacts. External user services are outside this phase.

```mermaid
flowchart LR
    A[Voice input] --> B[Activity and wake-word detection]
    B --> C[Local speech recognition]
    C --> D[Script detection and normalization]
    T[Typed input] --> D
    D --> E[Intent, entities and confidence]
    E --> F[Deterministic rules or specialist]
    E --> G[Local language model for a proposed plan]
    E --> H[Clarification or unsupported response]
    F --> I[Validated action plan]
    G --> I
    I --> J[Confirmation policy and simulated execution]
    J --> K[Local speech synthesis]
```

The implemented text baseline classifies the existing Phase 01 command taxonomy. Its router identifies missing fields, high-confidence unsupported requests, and some multi-step phrasing. Route decisions carry confidence, reasons, detected script, and confirmation requirements. The route object has no service execution privileges. Current entity patterns provide limited coverage. The existing action contracts remain the source of execution constraints.

The acoustic pipeline validates training audio and accesses original benchmark bytes for evaluation. Wake-word and TTS model training depend on separate rights-cleared audio.

The [desktop PoC](../poc/README.md) implements the text path through SQLite and a deterministic action gateway. It records external dispatch claims before calling simulated Gmail or Calendar providers. The runtime checks and coverage from that desktop implementation are in the [academic results](../poc/reports/PoC_Results_Table.md).
