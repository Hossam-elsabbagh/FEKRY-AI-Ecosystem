# Cosmic Crystal — full app image handoff

The user's final navigation is Home, Chats, Main Avatar, History and Profile. The central destination is labelled FEKRY and represented by the existing crystal avatar. Tasks and Calendar remain accessible through Home. Fifteen primary layouts cover the five destinations in dark, light and representative Arabic forms. Existing supporting screens retain their IDs and task flows.

The supplied 12-second video informed the Main Avatar composition: a large luminous orb, centered invitation, floating input, lower-edge light and a clear transition to results. These deliverables are static native Figma exports; they do not claim to reproduce the video's rendered 3D motion.

## Fix priorities applied

1. Replace ambiguous bottom navigation with the five requested destinations and a clear selected state.
2. Establish the crystal as the assistant's focal point while keeping functional content readable.
3. Separate conversation entry, history retention and profile controls into distinct pages.
4. Keep Tasks and Calendar easy to find after removing their tabs.
5. Normalize status alignment, touch areas and Arabic navigation direction.

## Export scope

The package contains all 270 phone screens as 2× PNGs (786 × 1704). Additional full-content images include offscreen content for pages that scroll. The image manifest maps filenames to native Figma node IDs. Exported images are design assets, not screenshots of an implemented Android application.

## Verification and limits

The five dark primary screens and representative light/Arabic screens were visually inspected. All 270 screens were checked for valid destination IDs and five navigation cells. The 15 current-destination tabs are intentional no-ops; the other 1,335 tab links navigate. The prior Calendar review also verified that lower agenda content is reachable by scrolling in Figma Present.

The independent finish reviewer returned **Ship** after inspecting the final overview, light/Arabic Main Avatar, mirrored Arabic Home, and full-content Home/Profile. The extra caption above the Main Avatar heading was removed. The final ZIP contains 270 phone PNGs, 10 full-content PNGs and one five-screen overview, and passed ZIP integrity and PNG-dimension checks.

At handoff, Figma Desktop reported locally saved changes awaiting reconnection. The PNG package is saved locally; an editable `.fig` backup accompanies it so the handoff does not depend on cloud synchronization.

Native Android IME, TalkBack, live providers and real speech recognition remain implementation work. Supporting Arabic routes use existing localized examples where available and fall back to the English prototype elsewhere. The local HTML demo predates this Figma redesign.

## Provenance

The crystal is the existing `design/brand/cosmic-crystal.png` artwork, reused through the original Figma avatar master. Icons reuse the repository SVG library. No new raster art was generated. The user's palette, screenshots and MP4 are design references; the PNGs are exported from editable Figma nodes.
