# pykaraoke — Design System v2 (Late-Night Club)

**Mood & Direction:** Late-night, dim, warm, and unhurried. Surfaces stay low-key in warm stone (light) and deep espresso-slate (dark, never `#000000`), reserving a single warm candlelit amber accent for the moments that matter: the next song, a confirmed seat, or the live playlist. Zero glassmorphism, zero neon-on-black, zero decorative gradient blobs.

---

## 1. Foundations

### 1.1 Color Palette (Light & Dark)

| Role | CSS Token | Light Hex | Dark Hex | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Primary** | `--color-primary` | `#8C4A19` | `#F2A668` | Primary CTA, active progress, confirmed seat |
| **On Primary** | `--color-on-primary` | `#FFFFFF` | `#2B1403` | Text & icons on Primary |
| **Primary Container** | `--color-primary-container` | `#FBE4D2` | `#542B0C` | Tonal buttons, active nav pill, "Mine" highlight |
| **On Primary Container** | `--color-on-primary-container` | `#3D1C04` | `#FDE8D7` | Text & icons on Primary Container |
| **Secondary** | `--color-secondary` | `#475A56` | `#A8C0BA` | Calm supporting actions, switches, secondary badges |
| **On Secondary** | `--color-on-secondary` | `#FFFFFF` | `#14221F` | Text & icons on Secondary |
| **Secondary Container** | `--color-secondary-container` | `#DCE6E3` | `#2C3B38` | Selected filter chips, neutral info tiles |
| **On Secondary Container** | `--color-on-secondary-container` | `#172421` | `#D8E6E2` | Text & icons on Secondary Container |
| **Tertiary** | `--color-tertiary` | `#6D455D` | `#D6A9C3` | Duet invitations, special editorial accents |
| **On Tertiary** | `--color-on-tertiary` | `#FFFFFF` | `#2E1324` | Text & icons on Tertiary |
| **Tertiary Container** | `--color-tertiary-container` | `#F2DDE8` | `#4A2A3D` | Duet inbox highlight, "+ @pseudo" tag |
| **On Tertiary Container** | `--color-on-tertiary-container` | `#2D1423` | `#F5E1EC` | Text & icons on Tertiary Container |
| **Surface Lowest** | `--color-surface-lowest` | `#FFFFFF` | `#121110` | Input backgrounds, recessed wells |
| **Surface Low** | `--color-surface-low` | `#F8F6F2` | `#191715` | Cards, panels, table containers |
| **Surface (Default)** | `--color-surface` | `#F3EFE9` | `#1F1C19` | Page canvas background |
| **Surface High** | `--color-surface-high` | `#EAE4DC` | `#282420` | Hover states, table headers, raised panels |
| **Surface Highest** | `--color-surface-highest` | `#E1D9CF` | `#332E29` | Active/pressed surfaces, segmented track |
| **On Surface** | `--color-on-surface` | `#1E1B18` | `#F2EDE6` | Primary headings & body copy |
| **On Surface Variant** | `--color-on-surface-variant` | `#575049` | `#BDB4AA` | Subtitles, hints, metadata, secondary icons |
| **Outline** | `--color-outline` | `#7A7168` | `#8C837A` | Interactive borders (inputs, outline buttons) |
| **Outline Variant** | `--color-outline-variant` | `#D2C9BE` | `#3B352F` | Subtle dividers, card hairlines |
| **Success** | `--color-success` | `#25643B` | `#7FD19C` | Confirmed status, met password rules |
| **On Success** | `--color-on-success` | `#FFFFFF` | `#0B2916` | Text on Success |
| **Success Container** | `--color-success-container` | `#D6EFE0` | `#1A4429` | "Vient" / "Actif" status chip fill |
| **On Success Container** | `--color-on-success-container` | `#0D301A` | `#D6EFE0` | Text & icon on Success Container |
| **Warning** | `--color-warning` | `#8A5300` | `#F0B65B` | Pending status, approaching time budget |
| **On Warning** | `--color-on-warning` | `#FFFFFF` | `#2C1900` | Text on Warning |
| **Warning Container** | `--color-warning-container` | `#FBE7C6` | `#4E3104` | "En attente" / "Non vérifié" chip fill |
| **On Warning Container** | `--color-on-warning-container` | `#382000` | `#FBE7C6` | Text & icon on Warning Container |
| **Error** | `--color-error` | `#A62B2B` | `#F28B82` | Danger buttons, invalid field border |
| **On Error** | `--color-on-error` | `#FFFFFF` | `#330808` | Text on Error |
| **Error Container** | `--color-error-container` | `#FADCD9` | `#5C1A18` | Error banners, "Refusé" / "Banni" chip fill |
| **On Error Container** | `--color-on-error-container` | `#450C0C` | `#FADCD9` | Text & icon on Error Container |
| **Info** | `--color-info` | `#2D5A7B` | `#8BBCE0` | Informational banners & toasts |
| **On Info** | `--color-on-info` | `#FFFFFF` | `#0E2538` | Text on Info |
| **Info Container** | `--color-info-container` | `#D8E9F5` | `#1D3D56` | Informational banner background |
| **On Info Container** | `--color-on-info-container` | `#102B3F` | `#D8E9F5` | Text & icon on Info Container |

### 1.2 WCAG 2.1 AA Contrast Table

All body text pairs exceed **4.5:1**; UI borders exceed **3.0:1**.

| Pair | Light Ratio | Dark Ratio | Requirement | Status |
| :--- | :--- | :--- | :--- | :--- |
| `on-surface` / `surface` | **14.96:1** | **14.56:1** | >= 4.5:1 | Pass |
| `on-surface` / `surface-lowest` | **17.14:1** | **16.40:1** | >= 4.5:1 | Pass |
| `on-surface` / `surface-highest` | **12.27:1** | **11.53:1** | >= 4.5:1 | Pass |
| `on-surface-variant` / `surface` | **6.92:1** | **8.30:1** | >= 4.5:1 | Pass |
| `outline` / `surface` (UI border) | **4.18:1** | **4.56:1** | >= 3.0:1 | Pass |
| `on-primary` / `primary` | **6.76:1** | **8.66:1** | >= 4.5:1 | Pass |
| `on-primary-container` / `primary-container` | **12.54:1** | **10.24:1** | >= 4.5:1 | Pass |
| `primary` / `surface` (text links) | **5.90:1** | **8.42:1** | >= 4.5:1 | Pass |
| `on-secondary` / `secondary` | **7.33:1** | **8.54:1** | >= 4.5:1 | Pass |
| `on-secondary-container` / `secondary-container` | **12.57:1** | **9.13:1** | >= 4.5:1 | Pass |
| `on-tertiary` / `tertiary` | **7.90:1** | **8.36:1** | >= 4.5:1 | Pass |
| `on-tertiary-container` / `tertiary-container` | **13.18:1** | **9.98:1** | >= 4.5:1 | Pass |
| `on-success` / `success` | **7.08:1** | **8.56:1** | >= 4.5:1 | Pass |
| `on-success-container` / `success-container` | **11.88:1** | **9.08:1** | >= 4.5:1 | Pass |
| `on-warning` / `warning` | **6.33:1** | **9.27:1** | >= 4.5:1 | Pass |
| `on-warning-container` / `warning-container` | **12.62:1** | **9.83:1** | >= 4.5:1 | Pass |
| `on-error` / `error` | **7.00:1** | **7.46:1** | >= 4.5:1 | Pass |
| `on-error-container` / `error-container` | **12.44:1** | **10.09:1** | >= 4.5:1 | Pass |
| `on-info` / `info` | **7.34:1** | **7.73:1** | >= 4.5:1 | Pass |
| `on-info-container` / `info-container` | **11.74:1** | **9.11:1** | >= 4.5:1 | Pass |

### 1.3 Typography (Self-Hosted, Zero CDN)

- **Display / Headline:** `Plus Jakarta Sans` (self-hosted `.woff2`), fallback `'Hiragino Sans', 'Hiragino Kaku Gothic ProN', 'Yu Gothic', 'Meiryo', sans-serif`
- **Body / UI:** `IBM Plex Sans` (self-hosted `.woff2`), fallback `'Hiragino Sans', 'Hiragino Kaku Gothic ProN', 'Yu Gothic', 'Meiryo', sans-serif`
- **Monospace (durations & countdowns):** `IBM Plex Mono` (`font-variant-numeric: tabular-nums`)

| Role | 320px / Mobile | Desktop (`>= 56rem`) | Weight |
| :--- | :--- | :--- | :--- |
| **Display** | `28px / 34px` (`1.75rem`) | `36px / 44px` (`2.25rem`) | 700 |
| **Headline** | `22px / 28px` (`1.375rem`) | `26px / 34px` (`1.625rem`) | 700 |
| **Title** | `18px / 24px` (`1.125rem`) | `20px / 28px` (`1.25rem`) | 600 |
| **Body** | `16px / 24px` (`1rem`) | `16px / 24px` (`1rem`) | 400 |
| **Label** | `14px / 20px` (`0.875rem`) | `14px / 20px` (`0.875rem`) | 600 |
| **Caption** | `12px / 16px` (`0.75rem`) | `12px / 16px` (`0.75rem`) | 500 |
| **Mono** | `14px / 20px` (`0.875rem`) | `14px / 20px` (`0.875rem`) | 500 (`tabular-nums`) |

### 1.4 Spacing, Radius, Elevation & Motion

- **Spacing (4px base):** `4, 8, 12, 16, 20, 24, 32, 40, 48, 64px` (`--space-1` to `--space-16`).
- **Radius:** `xs: 4px`, `sm: 8px`, `md: 12px`, `lg: 16px`, `xl: 24px`, `full: 9999px`.
- **Elevation:**
  - `Level 0`: Tonal surface stepping (`surface` -> `surface-low` -> `surface-high`), no shadow.
  - `Level 1`: Subtle lift (`--elevation-1`) for raised cards & sticky headers.
  - `Level 2`: Floating (`--elevation-2`) for open select menus, toasts, and modal dialogs.
- **Motion:** `fast: 150ms`, `normal: 240ms`, `slow: 360ms` with `cubic-bezier(0.2, 0, 0, 1)`. Under `@media (prefers-reduced-motion: reduce)`, all durations collapse to `1ms`.

### 1.5 Inline SVG Icon List (24x24 grid, 2px stroke, rounded caps)

`mic`, `calendar`, `map-pin`, `users`, `clock`, `music`, `plus`, `minus`, `check`, `x`, `chevron-left`, `chevron-right`, `chevron-down`, `menu`, `sun`, `moon`, `globe`, `log-out`, `user`, `shield`, `mail`, `lock`, `eye`, `eye-off`, `search`, `trash`, `ban`, `alert-circle`, `alert-triangle`, `info`, `check-circle`, `loader`.

---

## 2. Component Specifications

1. **Buttons** (`filled`, `tonal`, `outline`, `text`, `danger`, `icon-only`, `block`, `wide`, `loading`):
   - *Anatomy:* Optional 18px inline SVG leading icon + label (or 20px icon alone).
   - *Sizes:* Min `48px` height (`48x48px` for round icon-only).
   - *States:* Default, hover (tonal shift), focus (`2px solid var(--color-focus-ring)` with `2px` offset), active (`scale(0.98)`), disabled (`opacity: 0.45`, `cursor: not-allowed`), loading (`aria-busy="true"`, inline spinner).
   - *Accessibility:* Native `<button type="button|submit">`, `aria-label` on icon-only, `aria-disabled` or `disabled`.

2. **Navigation** (`header`, `phone drawer < 56rem`, `footer`, `back link`, `page header`):
   - *Anatomy:* Brand mark + pill nav (`aria-current="page"`) + FR/JA toggle + theme toggle + account menu.
   - *Accessibility:* `<header>`, `<nav aria-label="Navigation principale">`, drawer uses `aria-expanded` & `aria-controls`.

3. **Selection** (`filter chips`, `selection chips`, `segmented control`, `switch`, `stepper`, `checkbox`, `radio`, `select`):
   - *Anatomy:* Chips show a leading `check` SVG when selected (never colour alone). Switch uses `role="switch"` + `aria-checked`. Stepper has `-`, `tabular-nums` count, `+` (`48x48px` each).
   - *Accessibility:* Keyboard arrow navigation in segmented/radiogroup, `aria-expanded` on custom select.

4. **Status & Labels** (`status chip`, `tags`, `count badges`, `danger pill`):
   - *Anatomy:* Every status chip pairs a `16px` icon + tonal container + text label (`Vient`, `En attente`, `Ne vient pas`, `Refusé`, `Banni`, `Non inscrit`, `Actif`, `Non vérifié`, `Banni du site`).

5. **Cards & Panels** (`event card`, `plain/raised/dashed panel`, `stat card`, `empty-state`, `verification card`):
   - *Anatomy:* Event card uses a date column + title, place, seats, deadline. Stat card uses icon tile + label + `tabular-nums` figure.

6. **Lists & Rows** (`song row`, `duet inbox item`, `trailing-action row`, `link row`):
   - *Anatomy:* Song row has tile, title, owner, `tabular-nums` duration, trailing actions, and `.is-mine` primary-container highlight. Link rows place the `<a>` on the name inside so trailing buttons remain independent.

7. **Tables & Paging** (`admin table`, `pager`):
   - *Anatomy:* `.table-scroll` (`overflow-x: auto`) allows horizontal scroll on 320–390px while first column wraps cleanly. Pager shows `Précédent`, `Page x sur y` (`tabular-nums`), `Suivant`.

8. **Fields** (`text`, `email`, `password`, `search`, `leading icon`, `6-digit OTP`, `password checklist`):
   - *Anatomy:* `min-height: 48px`, `16px` font size (prevents iOS zoom). Password toggle is `48x48px` inside the trailing edge. Password checklist marks each rule with `check-circle` (met) or `alert-circle` (unmet).

9. **Feedback** (`inline note`, `boxed banner`, `toast`, `progress bar`, `loading`):
   - *Accessibility:* Error notes use `role="alert"`; toasts stack inside `aria-live="polite"`; progress bars use `role="progressbar"` with `aria-valuenow/min/max`.

10. **Dialogs** (`modal`, `destructive confirm`, `code-entry dialog`):
    - *Anatomy:* `role="dialog" aria-modal="true"`, two full-width stacked buttons on 390px. Code-entry dialog omits close button and ignores `Escape`.

11. **Data** (`duration/counter`, `stat tile`, `facts list`):
    - *Anatomy:* `<dl>` facts list with aligned label/value pairs; all counters use `--font-mono` + `tabular-nums`.

12. **Public Auth Card**:
    - *Anatomy:* Centered `max-width: 28rem` card between visitor header and footer.
