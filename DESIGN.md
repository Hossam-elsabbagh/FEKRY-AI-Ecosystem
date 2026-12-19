---
name: FEKRY Cosmic Crystal
description: Expressive Android assistant with a luminous crystal avatar
colors:
  midnight: "#080D22"
  electric-violet: "#633CE8"
  crystal-violet: "#A36BFF"
  ice-cyan: "#54DDEB"
  frost: "#DBFAFF"
  surface: "#111A35"
  elevated: "#223052"
  muted: "#B4BED8"
typography:
  display:
    fontFamily: Inter
    fontSize: 32sp
    fontWeight: 600
    lineHeight: 1.32
    letterSpacing: -0.02em
  body:
    fontFamily: Inter
    fontSize: 15sp
    fontWeight: 400
    lineHeight: 1.32
  arabic:
    fontFamily: Alexandria
    fontSize: 15sp
    fontWeight: 400
    lineHeight: 1.45
rounded:
  card: 16dp
  control: 18dp
  navigation: 30dp
spacing:
  small: 8dp
  medium: 16dp
  content: 24dp
components:
  button-primary:
    backgroundColor: "{colors.electric-violet}"
    textColor: "#FFFFFF"
    rounded: "{rounded.control}"
    height: 56dp
  button-secondary:
    backgroundColor: "{colors.elevated}"
    textColor: "{colors.frost}"
    rounded: "{rounded.control}"
    height: 56dp
  navigation:
    width: 369dp
    height: 88dp
    rounded: "{rounded.navigation}"
---
# Design System: FEKRY Cosmic Crystal

## Overview

**Creative North Star: "Cosmic Crystal"**

The Figma Android prototype is the authority for this redesign. The user requested the same palette and glass-orb avatar, with a more expressive visual presentation. Existing Inter and Alexandria typography, native component instances, screen identities and prototype routes remain the foundation.

## Colors

| Role | Dark | Light |
|---|---|---|
| Background | #080D22 | #F0F3FF |
| Surface | #111A35 | #FFFFFF |
| Elevated surface | #223052 | #E0E7FA |
| Primary action | #633CE8 | #633CE8 |
| Accent | #B48AFF | #633CE8 |
| Secondary | #54DDEB | #12677D |
| Text | #DBFAFF | #101831 |
| Muted text | #B4BED8 | #52617F |
| Success | #79E4C3 | #1B705A |
| Warning | #F3D38B | #78550B |
| Error | #FF9EBB | #AF315D |

## Layout

Phone reference: 393 × 852. Status area at top, 56-unit context bar, scrollable content below, fixed action area above five-destination navigation. Content margins are 24 units. Buttons are at least 56 units tall; navigation cells remain at least 48 units tall. Native implementation must convert typography to sp and respect system, IME and font-scaling insets.

## Typography

Home uses an asymmetric headline/orb stage. Voice uses a centered state title and larger orb. Functional screens lead with a 32-unit heading, 15-unit body and 16/14-unit card typography. Inter Semi Bold supplies hierarchy without replacing the incumbent family; Arabic retains Alexandria. Long labels wrap rather than shrink below 14 units. Secondary actions have quieter tonal fills; the main action is violet with white text. Content surfaces use 16-unit corners, controls 18, and the navigation container 24.

## Components

The primary navigation is Home, Chats, Main Avatar, History and Profile. Main Avatar is labelled FEKRY and uses a raised instance of the original crystal orb. The floating bar occupies x12/y740/w369/h88, with a 76-unit surface and five 69-unit-wide hit areas. Selected destinations receive a tonal container and emphasized label. Task and calendar routes belong to Home. Conversation entry belongs to Chats; assistant/review states belong to Main Avatar. Detail routes inherit their parent family's destination. Calendar days use seven real columns rather than space-aligned text.

The Main Avatar screen follows the user-provided reference: 236-unit orb, generous negative space, centered invitation, waveform and a floating composer. The exact brand palette remains #080D22, #633CE8, #A36BFF, #54DDEB and #DBFAFF; derived neutrals support text and surfaces. New primary destinations have dark, light and representative Arabic layouts. Home and Profile content scroll independently above the fixed navigation. Conversation examples are explicitly identified as examples, and History explains opt-in retention.

## Elevation & Depth

Navigation uses a subtle full border and tonal depth. The assistant stage uses a restrained lower-edge light, derived from the video reference. Preserve the crystal artwork rather than approximating it with CSS effects.

## Shapes

Cards use 16-unit corners, controls 18 and the floating navigation 30. The composer is a 60-unit pill.

## Do's and Don'ts

Do preserve the Cosmic Crystal palette and original avatar. Do keep task completion clear. Do label prototype examples honestly. Do not replace the five requested destinations.

The original crystal asset is reused from design/brand/cosmic-crystal.png. Its generation provenance remains attached to that source. No new raster art was generated for this redesign. Existing sixteen avatar state masters remain intact.

This is design/prototype work, not a running Android implementation. Existing motion and simulation limits remain. The local HTML prototype has not been synchronized with these new Figma compositions.

