# Shared AI contracts

Contracts define capability routing, NLU, dialogue state and action plans using JSON Schema Draft 2020-12. Model payloads can request a preview or confirmation. Trusted user consent and provider permissions are application state and are checked by deterministic validation before an action is eligible for execution. Phase 01 stops at interpretation and plan validation.

Action plans use ISO dates and times in date_expression and time_expression after NLU resolution. Original relative expressions remain in NLU input and annotations.
