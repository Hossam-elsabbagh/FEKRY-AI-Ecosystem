# Expressive Cosmic Crystal — 18 December 2026

This is the first-pass record. The subsequent [five-destination redesign](cosmic-five-destinations.md) supersedes primary screen and navigation details. The Calendar scrolling concern below was resolved by checking the lower agenda content in Figma Present.

[Open redesigned Home](https://www.figma.com/design/7AEjmVOiTict31pxhtn2v6?node-id=4-45)

Applied to all 262 existing Android screens on the original Figma page. The user selected visual expressiveness as the priority and explicitly retained the Cosmic Crystal palette and avatar style.

- Home now pairs a larger headline with the glass orb; Voice gives the orb a larger centered presence.
- Functional screens use stronger typography and quieter content panels. Redundant category captions are hidden and screen context appears in the app bar.
- Primary actions occupy a fixed lower action area, with an exit or typing alternative when available. Additional actions remain in scrollable content.
- Button text wraps within shared component constraints; controls grow for longer labels.
- Navigation selection follows the screen family, including detail routes.
- Calendar dates use a real seven-column layout.
- Dark and light screens retain the existing semantic palette; all sixteen avatar masters remain unchanged. No new raster artwork was generated.

The final structural audit reports **262 redesigned screens, 12 flow starts, 2,648 reaction-bearing nodes, zero invalid destinations, zero action controls below 48 × 48, and zero button-label overflows**. The extra reaction nodes are enlarged status targets, not new screen routes. The correction passes reported no changes to existing reactions. This is a graph/layout audit, not exhaustive click-through or a complete accessibility audit.

Seven exports were inspected: Home dark/light, Voice, Tasks, Calendar, reminder review, and Arabic Home. Their font-family audit reports Inter and Alexandria as expected. The independent Impeccable finish reviewer returned **ship, scoped to these seven exports**, with a request to confirm scrolling exposes the lower Calendar agenda card.

See [critique and priorities](impeccable-critique.md), [validation evidence](../exports/expressive/validation.json), and [exported screens](../exports/expressive/).

The connector reached its Starter plan limit, so the existing authorized Figma Desktop development plugin performed the work. The imported launcher remains **FEKRY — Orb & blue redesign**; its current code.js runs the read-only review/export helper. Do not rerun older generators: they would restore earlier layouts. Implementation sources are expressive.js with targeted corrections in fix-expressive.js, fix-labels.js and fix-surface.js. The initial build is guarded against duplicate execution.

The local HTML preview is not synchronized with these new Figma compositions. Full Arabic localization, advanced motion, exhaustive branch tests, TalkBack, font-scale behavior and Android device testing remain open. Speech, OCR and provider operations remain simulated.
