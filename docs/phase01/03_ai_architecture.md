# AI architecture

The target architecture uses [local-first processing](../architecture/local_first_ai_architecture.md), [cascaded routing](../architecture/intelligent_model_routing.md), and a [model selection strategy](../architecture/model_selection_strategy.md). The original server-based design is superseded for internal AI inference and orchestration by the local Android target. Provider network operations stay outside Phase 01.

The tracked proposal V2 describes the backend on pages 3–5. The local user stories preserve the same feature requirements, including current-draft confirmation, permission-aware Calendar access and user-controlled memory. Section 4 in the Phase 01 brief changes deployment topology. Local Android inference is the target and remains future implementation work.
