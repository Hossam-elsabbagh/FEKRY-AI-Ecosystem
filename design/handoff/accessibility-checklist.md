# Accessibility status

- PASS (automated): semantic text colors against background/surface/elevated meet 4.5:1. See exports/static-validation.json. This does not certify every rendered state.
- Implemented: keyboard-focus outlines; named navigation; labeled form fields; 48 px action buttons; scrollable content; reduced motion and OS preference support; polite state wording; color-independent status copy.
- Partial: Arabic hero and bilingual example, mirrored layout/navigation, isolated mixed-script blocks. English remains in many Arabic-layout screens. Full translation and native bidi review pending.
- Pending: TalkBack, switch access, large text on Android, full focus-order audit, notification controls, every Figma frame, user testing.
- Known: generic form fields are scaffold text editors, not complete native date/time or recipient controls. Desktop studio controls are outside the simulated Android UI.
