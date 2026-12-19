# Android handoff

Kotlin/Jetpack Compose is proposed in the latest milestone. Map semantic colors to Material 3 ColorScheme; retain custom FEKRY surfaces and primary-container roles. Use Scaffold + NavigationBar with five destinations; central FEKRY item opens assistant. NavigationSuite alternatives for tablets are outside this phase.

| Design primitive | Compose mapping |
|---|---|
| Task/action/event/study card | Card + Column + typed UiState |
| Review | ModalBottomSheet (future refinement) or dedicated review destination |
| Composer | OutlinedTextField + IconButton, explicit send semantics |
| Avatar | Layered vector assets + updateTransition, lifecycle-aware |
| Status | Icon + readable label + polite live-region semantics |
| Calendar | LazyVerticalGrid or verified accessible calendar component |
| Permissions | Explanation screen followed by Android permission contract |
| Image selection | Android Photo Picker for user-selected image only |
| Memory | Explicit save/delete controls; Room preferences |

Use WindowInsets.safeDrawing and actual status/navigation insets, not fixed physical-pixel heights. 393×852 is a design reference; 360/412 checks are representative. Content scrolls above bottom navigation. No minimum content width that forces horizontal scrolling. Respect fontScale up to 200%, and test TalkBack before release.

Inter + IBM Plex Sans Arabic preferred; local scaffold uses installed-font fallbacks. Bundle licensed font files only after license review. Direction comes from locale; use start/end padding. Mirror directional arrows and traversal, not logos, clocks or media play triangles. Isolate addresses, dates and English runs with BidiFormatter. Spoken and typed Arabizi remain Latin script.

ActionDraft carries version + exact payload; approval binds to both. Any edit clears approval. Gate checks connectivity, OAuth scope and schema before external writes. Durable per-step receipts distinguish completed, rejected and unknown. Never resend an unknown Gmail action automatically; reconcile first. Calendar retry includes only uncompleted steps, keyed against receipts.

Memory and conversation context are separate. Retain audio/OCR/dialogue transiently by default. Never log tokens or user content. Google account metadata shown here is fictional. No mandatory sign-in for local tasks; no server fallback. Spotify is official-app/web handoff; YouTube uses official search and selected watch URL, reporting handoff rather than playback.

Accessibility: each interactive control ≥48 dp; semantic role, label, state; focus order title → status → content → primary action → secondary actions → nav. Decorative avatar layers are hidden from accessibility; one system-state label replaces them. Errors focus a summary and preserve input. Reduced motion preserves labels, progress and results. Android device QA remains pending.
