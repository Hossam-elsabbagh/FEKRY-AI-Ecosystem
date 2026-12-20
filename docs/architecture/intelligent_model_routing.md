# Intelligent model routing

D1 selects an initial route by capability, supported modality, model availability and memory. D2 evaluates structure, consistency, missing fields and calibrated confidence. D3 handles clarification, cancellation and pending action review. D4 allows only resource-eligible fallbacks within a fixed attempt and timeout budget. Model confidence is evaluated using per-model calibration. Model output carries neither permission nor confirmation.

Model-backed routes are capability selections. A selected encoder checkpoint does not include FEKRY intent or slot heads. The deterministic route prototype evaluates illustrative inputs and has no learned components.

The prototype consumes readiness and validation flags from its caller. Production adapters must derive those flags from observed resource and schema checks. Pretrained checkpoint availability alone does not imply a FEKRY task capability.
