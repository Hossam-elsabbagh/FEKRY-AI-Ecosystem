# FEKRY interface critique — 18 December 2026

Method: design review only (detector not applicable, native platform).

Scope: existing editable Android Figma prototype. Live dark Home inspected in Figma Desktop; native layer structure inspected for dark/light Home, Voice, Tasks, Calendar and reminder review. The findings describe the pre-redesign interface. These scores are provisional design judgments, not measured usability results. Native runtime accessibility was not tested.

The identity is distinctive: the crystal orb, navy, violet and cyan belong together. The composition is less distinctive. Many screens use the same vertical sequence of category label, heading, cards and equal-width buttons. The redesign should give that identity a stronger composition and more purposeful hierarchy, which matches the user's confirmed preference for expressiveness.

| Priority | Finding | Evidence and effect | Fix |
|---|---|---|---|
| P1 / F1 | The assistant's primary action competes with content and can require scrolling. | Voice content is 730.6 units tall inside a 664-unit viewport; Home is 1084.6 units tall. Voice's main control follows the orb, transcript and waveform. | Keep the main action and an exit or typing alternative in a fixed lower action area, above navigation. |
| P1 / F2 | Small secondary text weakens readability. | Navigation labels are 10 units; Home card details are visually small at the 393-unit design width. | Increase navigation and content text; keep semantic contrast in both themes. Test larger Android font scales during implementation. |
| P1 / F3 | Calendar columns depend on spaces in proportional text. | The December calendar is one text block with space-aligned dates. | Use actual seven-column layout with consistent cell bounds and a clear selected date. |
| P1 / F4 | Navigation does not consistently express location. | Generated active styling compares a destination key with the exact screen ID; detail and review routes lack a matching family selection. The assistant tile is persistently emphasized. | Map routes to their navigation family and apply a visible selected container plus label emphasis. |
| P2 / F5 | Visual hierarchy is repetitive. | Home's day summary, study session and project check-in all use similarly sized rounded cards; shared templates flatten distinctions between assistant, planning and review screens. | Give Home a composed orb/headline stage, voice a centered state stage, and functional screens stronger titles and quieter content rows. |
| P2 / F6 | Category labels add noise without helping the task. | “YOUR EVERYDAY COMPANION”, “AI ASSISTANT & VOICE” and “ACTION REVIEW & EXECUTION” appear above the working content. | Put concise screen context in the app bar and remove redundant category labels from the content flow. |
| P2 / F7 | Simulation controls compete with real task actions. | Voice lists “No speech detected” and “Microphone denied” alongside “Finish speaking”. | Keep the primary action prominent; separate scenario controls in prototype tooling during future product implementation. Preserve demonstration routes for this design task. |
| P1 / F8 | Arabic coverage is incomplete. | Existing project handoff documents representative Arabic states rather than complete localization. | Preserve RTL reading order and Arabic fonts now; complete translated copy and test mixed Arabic/Latin dates and times before release. |
| P2 / F9 | Status and help remain prototype-level. | The shared app bar says “On-device”; runtime readiness is explicitly simulated. Help is a static route. | In implementation, derive status from actual readiness, provide contextual explanations and announce changes through Android accessibility semantics. |

| Heuristic | Before / 4 | Finding that earns the next point |
|---|---:|---|
| System status | 3 | F9 → 4 |
| Real-world language | 2 | F6, F8 → 3 |
| User control | 3 | F1 → 4 |
| Consistency | 2 | F4 → 3 |
| Error prevention | 3 | F7 → 4 |
| Recognition | 2 | F3, F4 → 3 |
| Efficiency | 2 | F1 → 3 |
| Minimalist hierarchy | 2 | F5, F6 → 3 |
| Error recovery | 3 | F7, F9 → 4 |
| Help | 2 | F9 → 3 |

Provisional total: **24/40 — significant improvements needed**. No post-redesign score is asserted without an equivalent full review.

Cognitive load: Home exposes six task actions plus five destinations, although some are below the fold. Single focus, hierarchy and progressive disclosure are the weakest checklist items. Separate navigation from the immediate task choice, and make the voice action unmistakable.

Emotional journey: the orb creates a welcoming first impression; dense repeated panels then dilute that impression. Transcript review and exact-time confirmation are useful reassurance points. Retain them, make their decision controls easy to reach, and let the result state clearly close the interaction.

Strengths: recognizable avatar artwork; established light/dark semantic palettes; explicit review, cancel, error and partial-success branches.

Persona risks: a first-time user may confuse simulated error triggers with everyday controls (F7); a distracted one-handed user must scroll to a voice action (F1); a low-vision user struggles with secondary text (F2); an Egyptian Arabic user encounters incomplete localization (F8). Screen-reader and predictive-Back behavior remain untested because this is a Figma prototype.

Recommended order: F1/F4 navigation and action hierarchy, F2/F3 readability and calendar structure, F5/F6 expressive composition, then F8/F9 native localization and runtime semantics. F7 needs a separate product/prototype presentation decision.

Run notes: no web detector or browser overlay applies to this native design. Figma MCP returned its Starter plan call limit; inspection/editing used the existing local Figma Desktop development plugin. No live server was started. First critique for this target; no trend asserted. Scope and visual priority were confirmed with the user before editing.
