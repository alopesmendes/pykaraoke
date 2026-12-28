---
name: responsive-components
description: Adaptive, resizable UI for the pykaraoke static frontend. Container queries for components that sit in several places (cards, rows, dialogs), the two layout switches, reflow at 320px, 200% text and 400% zoom, touch targets, long French and Japanese labels. Use when building or changing a page or component layout in frontend/, when a layout breaks at some width, when a component must fit a card, a row or a dialog, or when asked about responsive, resizable, mobile or zoom behaviour.
---

# Responsive components (pykaraoke frontend)

Plain CSS in `frontend/css/`, no framework, no CDN, no layout JavaScript. A component must work at
any width it is given, not only at the widths of a design export.

The sizes and states come from the design system: `frontend/design/pykaraoke_design_system_v2_foundations_specs.md`
(§1.3 type, §1.4 spacing and motion, §2 components). This skill is about how they resize.

## Widths to design and test

| Width | Why |
|---|---|
| 320px | Smallest supported width. No horizontal page scroll. |
| 390px | Main phone. The reference for most exports. |
| 768px | Tablet. Admin tables. |
| 1280px | Desktop. The reference for the desktop exports. |

Also test the text size at 200% and the page at 400% zoom (about 320 CSS pixels wide). See below.

## Two layout switches, not more

The design system switches at one width: **56rem (896px)**. Below it: the phone header with the
drawer, and the mobile type sizes. From it: the desktop header and the desktop type sizes.

`components.css` already has `40rem` and `48rem` media queries. Do not add a new viewport
breakpoint for one component. A component that changes with the space it has gets a container
query (next section).

## Components adapt to their container, not the viewport

An event card can sit in a list, a dialog or a narrow column. Let the card query its own
container:

```css
.event-card {
  container-type: inline-size;
  container-name: event-card;
}

@container event-card (min-width: 28rem) {
  .event-card__body {
    grid-template-columns: auto 1fr auto;
  }
}
```

Rules:

- Name every container with `container-name`, so each query targets the right one.
- A component queries only its own container. Never query the viewport from inside a component.
- Use `container-type: inline-size`. Not `size`: that collapses the height to zero.
- Do not set `container-type` on an element whose width depends on its children (a bare
  `inline-block` wrapper). The container needs a width from its parent.
- Put `container-type` on the element that is the slot (the list, the card, the dialog body), not
  on every child.

Components that need it: event card, song row, stat card, panel, auth card, dialog body, inbox item.

## Layout primitives that do not overflow

- Flex or grid children that hold text get `min-width: 0`, or long text pushes the row wider than
  the screen.
- Grids of cards use a `min()` floor so they never exceed the screen at 320px:
  `grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));`
- Long words (a pseudo, a URL, a place name) get `overflow-wrap: anywhere`.
- Titles may wrap to two or three lines. Do not give a text container a fixed `height`. Use
  `min-height` on buttons and cards.
- `white-space: nowrap` only for numbers, durations, counters and short labels. Long labels wrap.
- Do not truncate a label with an ellipsis unless the full text is shown somewhere else. A
  `title` attribute is not reachable on touch.
- Japanese has no spaces, so it does not wrap at word boundaries. Check a long Japanese title and
  a long French label at 320px. Do not set `word-break: break-all` on whole pages.
- Tables: wrap in `.table-scroll` (`base.css`). The first column may wrap. Action columns keep their width.
- Icons are `1em` or the sizes in the spec (16, 18, 20, 24px), with `flex: none`. Icons do not
  scale with the viewport.
- Use `max-width: 100%` and `width: 100%` for fields, not a fixed pixel width.
- Full-height dialogs and the drawer use `dvh` (with a `vh` line before it as fallback), so the
  mobile browser bar does not cover the bottom.

## Sizes that resize

- Font sizes come from the role tokens (`--body-md`, `--title-lg`, and so on), in `rem`. No `px`
  font sizes on text containers.
- Touch targets: `min-width: 48px; min-height: 48px`. Padding alone does not make a target.
- Form fields use a 16px font size or more, so iOS does not zoom the page on focus.
- Spacing comes from `--space-*` tokens. Fluid page margins stay in `base.css`.
- Colours come from tokens only. A hex value in a component rule breaks dark mode.

## Zoom and text resize (must pass)

- **200% text size.** Set `html { font-size: 200% }` in the browser test. Nothing is clipped, and
  nothing overlaps.
- **400% zoom** (about 320 CSS px). No horizontal scroll, except inside `.table-scroll`
  (WCAG 1.4.10 reflow).
- No `overflow: hidden` on a box that holds text, unless its height is fixed by design and the text
  is tested at 200%.
- Motion: durations come from the motion tokens. `prefers-reduced-motion` collapses them, so new
  animation must use the tokens and not hard-coded times.

## Interaction at every width

- Nothing is shown on hover only. A hover menu needs a tap or keyboard path too.
- Focus is visible at every width and in both themes. `base.css` has the `:focus-visible` rule;
  the v2 spec names the ring colour `--color-focus-ring`, which the v2 tokens must add.
- A component that opens (drawer, select menu, dialog) returns focus to the control that opened it.
- No layout is computed in JavaScript (no `ResizeObserver` to pick a layout). The only script
  allowed here is the drawer toggle and the existing page code.

## Checking a layout

1. Render at 320, 390, 768 and 1280px, in light and dark. Use the headless Chrome pattern of
   `frontend/scripts/verify-page.e2e.mjs`.
2. At 320px, check that the page does not scroll sideways. Outside `.table-scroll`, the test is:

   ```js
   document.documentElement.scrollWidth <= document.documentElement.clientWidth
   ```

3. Set `document.documentElement.style.fontSize = "200%"` and check the page again.
4. Tab through the page at 320px. Every focus ring is visible.
5. Run `npm test --prefix frontend`, and `npm run e2e --prefix frontend` when Chrome is available.

Say what was checked and at which widths. A layout that was only read, not rendered, is not
verified.

## Where the code goes

| Change | File |
|---|---|
| Type scale, spacing, page margins, shared primitives | `frontend/css/base.css` |
| A component (its states, its container queries) | `frontend/css/components.css` |
| A page's own layout, when no component fits | a named class in `components.css`; no page has its own `<style>` block |
| Colour, shape, elevation, motion values | `frontend/css/tokens.css` only |

Keep the page markup free of inline `style` attributes, except for values that come from data
(a progress width set through `--progress`).
