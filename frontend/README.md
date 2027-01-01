# pykaraoke frontend

A static frontend for the pykaraoke JSON API: plain HTML, CSS and ES modules. No framework, no
bundler, no runtime dependency. It works from 320px wide and switches between French (source
language) and Japanese.

The design references live in `design/`. They are never linked from a page and never deployed.

## Run it

Start the API, then serve this folder from a second terminal:

```bash
make dev                              # JSON API on http://localhost:8000
python -m http.server 5500 -d frontend  # this frontend on http://localhost:5500
```

The API base URL is chosen by the host serving the page, in `js/config.js` (`apiBaseFor`): the dev static site
(`pykaraoke-web-dev.onrender.com`) uses the dev API, the production static site (`pykaraoke.onrender.com`)
uses the production API, and any other host (localhost, a LAN IP) uses `http://localhost:8000`.

## Folder map

```
frontend/
    index.html              # entry: redirects by session state
    sign-in.html
    sign-up.html
    events.html             # event list, filter chips "Toutes" and "Inscrit"
    event.html              # one event: sign-up, intent, guests, cancel
    playlist.html           # budget, paged song list, duet requests and inbox
    history.html            # closed events the caller joined
    admin/
        events.html         # staff only
        roster.html         # staff only
        participant.html    # staff only
    css/
        tokens.css          # v2 design tokens, written by hand (see docs/FRONTEND.md)
        base.css            # type scale, spacing, shape, layout, breakpoint
        components.css      # buttons, chips, cards, dialogs, forms, tables
    js/
        config.js           # API_BASE
        api.js              # the only fetch wrapper
        data-cache.js       # last known answers, shown while the server wakes up
        outbox.js           # changes waiting to be sent
        session.js          # tokens in localStorage, sign-in state
        i18n.js             # loads locales/, applies translations
        ui/                 # shared helpers, one module per job
            dom.js          # paths, elements, buttons, status chips
            layout.js       # boot, site header and footer
            theme.js        # light and dark
            format.js       # dates and durations
            saved-view.js   # saved data first, then live data
            outbox-strip.js # waiting and refused changes, under the header
            feedback.js     # messages, errors, toasts, dialog
        icons.js            # outline icons as inline SVG
        password.js         # the five sign-up password rules, as the API checks them
        pages/              # one module per page; playlist-duets.js is shared by the playlist
    locales/
        fr.json             # source language, defines the keys
        ja.json             # same keys as fr.json
    scripts/
        check-i18n.mjs      # fails on a missing or unused key
        api.test.mjs        # tests for js/api.js (npm test)
        data-cache.test.mjs # tests for js/data-cache.js (npm test)
        saved-view.test.mjs # tests for js/ui/saved-view.js (npm test)
        outbox.test.mjs     # tests for js/outbox.js (npm test)
        offline.e2e.mjs     # the pages while the server sleeps, in Chrome (npm run e2e)
        ui.test.mjs         # tests for js/i18n.js, ui/format.js, session.js (npm test)
        password.test.mjs   # tests for js/password.js, the five password rules (npm test)
        paths.test.mjs      # every page's stylesheets and scripts exist (npm test)
        verify-page.e2e.mjs # verify.html and the admin validation UI in headless Chrome (npm run e2e, needs Chrome)
    design/                 # reference only: Stitch exports and screen notes
        README.md           # maps each page to its Stitch export and endpoints
        html/               # Stitch HTML exports (reference only)
```

## Design rules

- **Tokens.** Colours, type and shape come from `css/tokens.css`, which is generated from the
  design system's colour roles (seed `#caf7f9`, Material 3). Light and dark themes are both
  defined. `data-theme` on `<html>` overrides `prefers-color-scheme`. Text pairs must reach WCAG AA
  (4.5:1 for body text). A pair that fails steps to the next darker tone, and the generator
  reports it.
- **Type and spacing** use `clamp()` and the system font stack. The reference typefaces are Alata
  (headings), Instrument Sans (UI and body) and Source Code Pro (durations and counters). Load
  them only if they are added to the project; the stack falls back cleanly.
- **One breakpoint at 48rem, and one for the header at 56rem.** Below 56rem the header shows a menu
  button that opens a drawer with the navigation; above it the navigation is a row of pills, which
  never wrap, in a header bar up to 80rem wide. From 48rem the content is two columns on the event
  and playlist pages. Grids use `repeat(auto-fit, minmax(min(100%, 18rem), 1fr))`. Forms and dialogs use
  `width: min(100%, 36rem)`. Admin tables scroll inside their own wrapper. The admin count cards and the pager switch at 40rem, and the
  admin filter bar goes to one row at 56rem.
- **No inline styles.** No `<style>` blocks and no `style=` attributes, except the progress width,
  which is set through a CSS custom property.
- **Motion** is short (100ms for state changes, 250ms to enter a surface, 150ms to leave it) and
  only animates transform, opacity and colour. `prefers-reduced-motion` turns it off.
- **Touch targets** are at least 48px high.

## Safe rendering

User data (pseudos, event titles, song titles, URLs) is written with `textContent` or
`<template>`, never `innerHTML`. `grep -rn innerHTML frontend --include=*.js` should show no API
data.

## Authentication and storage

Access and refresh tokens are kept in `localStorage`. Any script running on the page can read
them, so the frontend must never load third-party scripts. `js/api.js` sends the Bearer token,
renews it once on a 401, and then signs the user out to `sign-in.html` with a message if the
renewal fails. The pages also keep their last known data there, without full names, and use it for up to 7 days.
See `docs/SECURITY.md`.

## Checks

```bash
node frontend/scripts/check-i18n.mjs    # every key in fr.json and ja.json, and every key used
npm test --prefix frontend              # unit tests for js/api.js (fake fetch, no server)
npm run e2e --prefix frontend           # the verification page in headless Chrome, against a mock API
make check                              # the full local gate
```

## Languages

French (`fr`) is the source. Every user-facing string is a key in `locales/fr.json`, with the same
key in `locales/ja.json`. Adding a string means adding it to both files, and `check-i18n.mjs`
enforces it.

## Documentation

The full frontend guide is in `docs/FRONTEND.md`. Behaviour changes update that file and
`CHANGELOG.md` under `## [Unreleased]`.
