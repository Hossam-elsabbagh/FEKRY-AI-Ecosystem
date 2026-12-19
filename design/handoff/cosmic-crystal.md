# Cosmic Crystal redesign

[Figma design](https://www.figma.com/design/7AEjmVOiTict31pxhtn2v6?node-id=4-45)

Applied 18 December 2026 following the user's supplied Cosmic Crystal reference. This replaces the Miss Minutes / TVA direction.

- Avatar: generated iridescent glass sphere with violet and cyan internal ribbons. Sixteen existing component identities retained. The artwork is raster; surrounding state energy, lighting and layout remain editable. These are static state treatments, not new advanced animation.
- Palette: midnight #080D22, primary action #633CE8, violet #A36BFF, cyan #54DDEB and icy white #DBFAFF. Semantic foreground colors adjust slightly for contrast; light mode uses pale violet and cyan surfaces.
- Surfaces: layered translucent fills, 20 px background blur, soft shadow, gradient border and rounded corners. Primary actions use a violet gradient with white text. Headings use Inter Semi Bold at 28 px with tighter line height.
- Scope: all 263 screen-size frames (262 screens and one reminder overlay), 16 avatar masters, 863 panel treatments and 265 primary button components/instances. All remain on page 0:1.
- Preservation: before/after comparison found no changes to the 2,388 existing reaction-bearing nodes. Twelve flow starts were unchanged. The count measures nodes with reactions, not individual actions.
- Verification: dark and light Home visually reviewed; local 120-screen graph has no broken action targets; all 16 avatar SVGs parse; 42 solid semantic text/background pairs meet 4.5:1 with minimum 4.84:1. This is not an exhaustive contrast audit of every translucent composition.

The full-resolution generated PNG is retained at `brand/cosmic-crystal.png`. Standalone SVG wrappers are in `avatar/`. `brand/cosmic-states.json` is the rebuild source. The local browser preview and token files have been synchronized.

Figma's direct editing quota was exhausted, so the existing authorized Desktop plugin performed the changes. Its currently imported launcher name remains **FEKRY — Orb & blue redesign**. `redesign-plugin/cosmic.js` applies the theme; `polish.js` corrects paint ordering, primary actions, typography and orb cropping. Do not run the older continuation or TVA source to preserve the current styling.

Figma AI credits were used to generate the orb. The existing simulation limits remain: no live AI, speech, OCR, email or scheduling integration; advanced avatar animation and exhaustive branch/accessibility review remain separate work.
