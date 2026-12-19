# FEKRY — Living AI design and prototype

[Open the Figma design](https://www.figma.com/design/7AEjmVOiTict31pxhtn2v6) · [Play the reminder prototype](https://www.figma.com/proto/7AEjmVOiTict31pxhtn2v6?node-id=4-125&starting-point-node-id=4%3A125&page-id=0%3A1&scaling=scale-down)

Current Figma direction: **Expressive Cosmic Crystal**, retaining the supplied glass-orb style and midnight navy, electric violet and icy cyan palette. All 262 screens received a stronger layout and typography system, fixed primary-action areas, clearer navigation selection and a properly aligned calendar. Sixteen avatar masters remain intact. Dark, light and representative Arabic screens stay on the same page. Final structural audit: 12 flow starts, zero invalid destinations and zero button-label overflows. See [redesign details](handoff/expressive-redesign.md) and [prioritized critique](handoff/impeccable-critique.md). The local browser prototype retains the earlier composition.

The Desktop continuation completed: **262 native screens, 2,378 wired controls, 12 flow starts**, with no missing or invalid destinations. All screens, components and handoff cards are on **FEKRY — Complete Design & Prototype**. The reminder journey and overlay cancellation were tested in Present; light Home-to-listening navigation was also verified.

See [Figma status](handoff/figma-links.md), [validation report](handoff/prototype-test-report.md), and [continuation plugin](figma/finish-plugin/README.md). The continuation is already imported in Figma Desktop. Rerunning is unnecessary and would restore scripted reactions over manual interaction changes.

Advanced avatar motion, full Arabic localization, exhaustive branch review and final visual/accessibility QA remain unfinished. This is a simulated prototype. Speech, OCR, email, permissions and scheduling do not use live services. No production code or model weights were changed; nothing was committed or pushed.

The [local browser prototype](prototype/index.html) remains available offline. It contains 120 screen definitions and ten scripted journeys. Assets include 16 avatar SVG states, 48 base icons plus 5 navigation variants, tokens and handoff specifications. Supporting screens share templates.

## Rebuild

Run `python design/tools/build.py` from the repository root. This rebuilds SVGs, tokens, data and `figma/code.js` from the original generator sources. No external Python dependencies are needed. Run `python design/tools/validate.py` for static graph and asset checks. The optional browser QA script requires Playwright and an installed Edge browser.

Read [scope and discrepancies](handoff/scope-and-sources.md), [requirements traceability](handoff/requirements-traceability.md), and [validation results](handoff/prototype-test-report.md) before presenting the prototype.
