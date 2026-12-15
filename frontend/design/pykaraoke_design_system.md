---
name: "pykaraoke — Material 3 Design System"
description: "Material 3 (Material You) design system seeded from pale cyan #CAF7F9 for pykaraoke, an invite-only karaoke night planner in French and Japanese."
---

## Overview

**pykaraoke** is a private, invite-only web application where a close-knit group of friends organize karaoke nights, RSVP with guests, and build a shared, time-budgeted song playlist together. Built on **Material 3 (Material You)**, the interface balances crisp utility with a warm, celebratory late-night club energy. Tonal surfaces replace heavy drop shadows, generous M3 corner radii keep cards and controls approachable, and every interactive element respects 48dp touch targets and WCAG AA contrast.

## Colors

The palette is derived from the primary seed **`#CAF7F9`** (pale cyan). In light mode, `#CAF7F9` anchors `primary-container` for selected states, active chips, and the Floating Action Button (FAB), paired with a dark `on-primary-container` ink for high legibility. Main filled buttons use the deeper `primary` tone (`#3B6567`) with `#FFFFFF` text so every action meets WCAG AA (≥ 4.5:1). Dark mode uses deep neutral-cyan surfaces (`#111414` to `#333535`)—never pure `#000000`—with crisp tonal elevation. Status is never conveyed by color alone: every status chip pairs its tonal fill with an icon and a text label.

```yaml
colors:
  primary-0: "#000000"
  primary-10: "#002021"
  primary-20: "#043638"
  primary-30: "#224D4F"
  primary-40: "#3B6567"
  primary-50: "#547E80"
  primary-60: "#6D989A"
  primary-70: "#88B3B5"
  primary-80: "#A2CED1"
  primary-90: "#BEEBED"
  primary-95: "#CCF9FB"
  primary-99: "#F2FFFF"
  primary-100: "#FFFFFF"
  secondary-0: "#000000"
  secondary-10: "#0F1E1F"
  secondary-20: "#243334"
  secondary-30: "#3A4A4A"
  secondary-40: "#516162"
  secondary-50: "#6A7A7B"
  secondary-60: "#839494"
  secondary-70: "#9EAEAF"
  secondary-80: "#B9CACA"
  secondary-90: "#D5E6E6"
  secondary-95: "#E3F4F5"
  secondary-99: "#F2FFFF"
  secondary-100: "#FFFFFF"
  tertiary-0: "#000000"
  tertiary-10: "#221B00"
  tertiary-20: "#39300C"
  tertiary-30: "#514620"
  tertiary-40: "#695E35"
  tertiary-50: "#83764C"
  tertiary-60: "#9E9063"
  tertiary-70: "#B9AB7B"
  tertiary-80: "#D5C695"
  tertiary-90: "#F2E2AF"
  tertiary-95: "#FFF0C4"
  tertiary-99: "#FFFBFF"
  tertiary-100: "#FFFFFF"
  neutral-0: "#000000"
  neutral-10: "#1A1C1C"
  neutral-20: "#2F3131"
  neutral-30: "#454747"
  neutral-40: "#5D5F5E"
  neutral-50: "#767777"
  neutral-60: "#909191"
  neutral-70: "#AAABAB"
  neutral-80: "#C6C7C6"
  neutral-90: "#E2E2E2"
  neutral-95: "#F0F1F0"
  neutral-99: "#FCFCFC"
  neutral-100: "#FFFFFF"
  neutral-variant-0: "#000000"
  neutral-variant-10: "#151D1D"
  neutral-variant-20: "#2A3232"
  neutral-variant-30: "#404848"
  neutral-variant-40: "#586060"
  neutral-variant-50: "#717979"
  neutral-variant-60: "#8A9292"
  neutral-variant-70: "#A5ADAD"
  neutral-variant-80: "#C0C8C8"
  neutral-variant-90: "#DCE4E4"
  neutral-variant-95: "#EAF2F2"
  neutral-variant-99: "#F6FEFE"
  neutral-variant-100: "#FFFFFF"
  error-0: "#000000"
  error-10: "#410002"
  error-20: "#690005"
  error-30: "#93000A"
  error-40: "#BA1A1A"
  error-50: "#DE3730"
  error-60: "#FF5449"
  error-70: "#FF897D"
  error-80: "#FFB4AB"
  error-90: "#FFDAD6"
  error-95: "#FFEDEA"
  error-99: "#FFFBFF"
  error-100: "#FFFFFF"
  light:
    primary: "#3B6567"
    on-primary: "#FFFFFF"
    primary-container: "#CAF7F9"
    on-primary-container: "#043638"
    secondary: "#516162"
    on-secondary: "#FFFFFF"
    secondary-container: "#D2E3E3"
    on-secondary-container: "#243334"
    tertiary: "#695E35"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#FFEEBA"
    on-tertiary-container: "#39300C"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#F9F9F9"
    on-background: "#1A1C1C"
    surface: "#F9F9F9"
    surface-dim: "#D9DADA"
    surface-bright: "#F9F9F9"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F3F4F3"
    surface-container: "#EDEEED"
    surface-container-high: "#E8E8E8"
    surface-container-highest: "#E2E2E2"
    on-surface: "#1A1C1C"
    surface-variant: "#DCE4E4"
    on-surface-variant: "#404848"
    outline: "#717979"
    outline-variant: "#C0C8C8"
    inverse-surface: "#2F3131"
    inverse-on-surface: "#F0F1F0"
    inverse-primary: "#A2CED1"
    shadow: "#000000"
    scrim: "#000000"
  dark:
    primary: "#A2CED1"
    on-primary: "#043638"
    primary-container: "#224D4F"
    on-primary-container: "#CAF7F9"
    secondary: "#B9CACA"
    on-secondary: "#243334"
    secondary-container: "#3A4A4A"
    on-secondary-container: "#D5E6E6"
    tertiary: "#D5C695"
    on-tertiary: "#39300C"
    tertiary-container: "#514620"
    on-tertiary-container: "#FFEEBA"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#111414"
    on-background: "#E2E2E2"
    surface: "#111414"
    surface-dim: "#111414"
    surface-bright: "#373A39"
    surface-container-lowest: "#0C0F0F"
    surface-container-low: "#1A1C1C"
    surface-container: "#1E2020"
    surface-container-high: "#282A2A"
    surface-container-highest: "#333535"
    on-surface: "#E2E2E2"
    surface-variant: "#404848"
    on-surface-variant: "#C0C8C8"
    outline: "#8A9292"
    outline-variant: "#404848"
    inverse-surface: "#E2E2E2"
    inverse-on-surface: "#2F3131"
    inverse-primary: "#3B6567"
    shadow: "#000000"
    scrim: "#000000"
```

## Typography

The type system pairs **Alata** (a friendly geometric sans) for display and headline moments with **Instrument Sans** for crisp UI labels, lists, and body copy, and **Source Code Pro** for song durations, countdowns, and tabular timestamps. Both French diacritics and Japanese katakana/kanji render cleanly with clear weight hierarchy across the Material 3 type scale.

```yaml
typography:
  display-lg:
    fontFamily: "Alata"
    fontSize: 44px
    fontWeight: 400
    lineHeight: 52px
    letterSpacing: -0.25px
  display-lg-mobile:
    fontFamily: "Alata"
    fontSize: 32px
    fontWeight: 400
    lineHeight: 40px
    letterSpacing: 0px
  display-md:
    fontFamily: "Alata"
    fontSize: 36px
    fontWeight: 400
    lineHeight: 44px
    letterSpacing: 0px
  display-md-mobile:
    fontFamily: "Alata"
    fontSize: 28px
    fontWeight: 400
    lineHeight: 36px
    letterSpacing: 0px
  headline-lg:
    fontFamily: "Alata"
    fontSize: 32px
    fontWeight: 400
    lineHeight: 40px
    letterSpacing: 0px
  headline-md:
    fontFamily: "Alata"
    fontSize: 28px
    fontWeight: 400
    lineHeight: 36px
    letterSpacing: 0px
  headline-sm:
    fontFamily: "Alata"
    fontSize: 24px
    fontWeight: 400
    lineHeight: 32px
    letterSpacing: 0px
  title-lg:
    fontFamily: "Instrument Sans"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: 0px
  title-md:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0.15px
  title-sm:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0.1px
  body-lg:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0.25px
  body-md:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0.25px
  body-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0.4px
  label-lg:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.5px
  label-sm:
    fontFamily: "Instrument Sans"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.5px
  mono-sm:
    fontFamily: "Source Code Pro"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
```

## Layout & Spacing

Mobile-first responsive layout built on a strict **4px / 8px** grid. On mobile viewports (`< 768px`), content flows in a single-column **Fluid Grid** with 16px page margins, a sticky Top App Bar, and a bottom Material 3 Navigation Bar. On tablet and desktop (`>= 768px`), navigation shifts to a persistent left **Navigation Rail** (80px) beside a centered **Fixed-Max-Width Grid** (max 1120px) with 24px–32px gutters. Every interactive target (buttons, chips, icon buttons, list rows) maintains a minimum 48px touch target height.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 16px
```

## Elevation & Depth

Hierarchy is expressed through **tonal surface layering** rather than heavy drop shadows. Base pages sit on `surface`, primary cards sit on `surface-container-low` or `surface-container`, and interactive overlays (dialogs, menus, snackbars) use `surface-container-high` / `surface-container-highest` or `inverse-surface`. Subtle 1px `outline-variant` borders separate outlined cards and table rows without visual clutter.

## Shapes

Material 3 rounded geometry gives the app an inviting, social feel. Small interactive controls (chips, text fields, segmented buttons) use `8px`–`12px` corners, standard cards use `16px`, dialogs and bottom sheets use `24px`, and primary buttons, pills, and FABs use `16px` (`lg`) or `full` pill radii.

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Interactions feel immediate and tactile. Micro-feedback on chips, buttons, and toggles completes in `100ms`, while dialogs, drawers, and snackbars enter with an M3 emphasized decelerate curve (`250ms`) and exit crisply (`150ms`). All transitions respect `prefers-reduced-motion` and animate only `transform`, `opacity`, and color.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 250ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone of voice**: Warm, friendly, and clear—like a group chat with friends planning a night out. Avoids stiff corporate phrasing and technical jargon.
- **Language**: French (`fr`) is the default source language; every user-facing string is centralized in a translation dictionary (`STRINGS.fr` / `STRINGS.ja`) so the header language switcher toggles the entire UI cleanly.
- **Capitalisation**: Sentence case across headings, buttons, chips, and navigation labels (`Se connecter`, `Ajouter une chanson`, `Demander un duo`).
- **Button labels**: Action-oriented verbs naming the outcome (`S'inscrire`, `Enregistrer`, `Annuler mon inscription`).
- **Status & empty states**: Every status combines color, icon, and text (`En attente`, `Accepté`, `Refusé`, `Non inscrit`). Empty states stay encouraging (`Aucune chanson pour l'instant. Ajoutez la première !`).
- **Numbers & dates**: French 24h time (`20h30`, `12 min`) with `tabular-nums` for durations, capacities (`14 / 20`), and countdowns.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Chip** → `@components/chip.html` — `chip-action`, `chip-input`, `chip-with-icon`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **List** → `@components/list.html` — `list-single`, `list-two-line`, `list-leading-icon`, `list-trailing-action`, `list-interactive`, `list-interactive-2`
- **Modal** → `@components/modal.html` — `modal-standard`, `modal-alert`, `modal-drawer`
