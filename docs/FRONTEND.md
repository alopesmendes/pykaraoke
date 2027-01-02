# Frontend

The web interface for the JSON API: static HTML, CSS and ES modules in `frontend/`. No framework,
no bundler, no runtime dependency. It works from 320px wide and switches between French (source)
and Japanese.

Run it: [frontend/README.md](../frontend/README.md). Design references: [frontend/design/README.md](../frontend/design/README.md).

## Status

| Part | State |
|---|---|
| Folder layout, tokens, CSS, API wrapper, session, i18n, UI helpers | Built (#43) |
| Nine pages and the entry page | Built (#43), tested in jsdom only |
| Admin users pages (#54) | Built. **Not run in a real browser yet**: only node tests, the i18n check and a syntax check |
| Password reset pages (#59) | Built. Node tests and the i18n check only. **Not run in a browser yet** |
| Verification page and admin validation (#56) | Built. `npm run e2e` runs it in headless Chrome against a mock API (47 checks, French and Japanese, 390px and 1280px). **Not run against the real API yet** |
| Locales (fr, ja) and the key check | Built. The Japanese is a first draft |
| Design System v2 rebuild (#70) | Built: every page and component on the v2 spec. `npm run e2e` runs `design-system.e2e.mjs` (527 checks, 11 pages at 320, 390, 768 and 1280px, light and dark, French and Japanese). Still open: the owner's review in a browser of the component sheet and of #60 and #61, and a run against `make dev` |
| Browser run (Tests checklist in #43) | **Partly done**: every page runs against a mock API. **Not run against `make dev`** |
| 320, 768 and 1280px comparison | Layout checked by the design run (no horizontal scroll, no clipped text at 200%). Visual comparison with the exports in `frontend/design/html/` is still by eye |

## Pages

| Page | Who | Calls |
|---|---|---|
| `index.html` | everyone | none. Redirects to `events.html` or `sign-in.html` |
| `sign-in.html` | visitor | `POST /sign-in/`, or `POST /sign-in/guest/` in guest mode ("Je suis invité·e": the pseudo only, no password, #75) |
| `404.html` | anyone | none. The static host serves it for an unknown address |
| `unavailable.html?reason=&next=` | anyone | `GET /api/me/` only, without a token: its 401 says the server is back. Reached when the API cannot answer (#61) |
| `sign-up.html` | visitor | `POST /sign-up/`, then goes to `verify.html` |
| `forgot-password.html` | visitor | `POST /password-reset/` |
| `reset-password.html` | visitor, with `#token=` in the link | `POST /password-reset/confirm/` |
| `verify.html` | signed in, not verified | `GET /api/me/`, `GET` / `POST /api/me/verification/`, `POST /api/me/verification/confirm/` |
| `events.html` | signed in | `GET /api/events/` (each card shows `seats_taken` of the capacity and a bar), `GET /api/me/participations/` |
| `event.html?id=` | signed in | `GET /api/events/<id>/` (the seat count and bar under the facts), `GET` / `POST` / `PATCH /api/events/<id>/participation/`. A guest gets the page read-only: their placement, no sign-up card, no save, cancel or playlist |
| `playlist.html?id=` | signed in | the playlist and budget routes, duet requests and the inbox. A guest sings as any singer does, duets included |
| `history.html` | signed in | `GET /api/me/participations/` |
| `admin/events.html` | staff | `GET` / `POST /api/admin/events/`, `DELETE /api/admin/events/<id>/` |
| `admin/roster.html?id=` | staff | the roster and placement routes. Each row shows the role; a guest row has no ban button |
| `admin/participants.html` | staff | `GET /api/admin/participants/` (with `role`, the role filter and the Rôle column), `GET /api/admin/events/`, `GET /api/admin/dashboard/`, and for the pending filter `GET /api/admin/password-reset-requests/` with accept and refuse |
| `admin/guests.html` | staff | `POST /api/admin/guests/import/` (multipart: the date and the CSV file). Shows the counts and the refused rows (#75) |
| `admin/participant.html?id=` | staff | `GET` / `DELETE /api/admin/participants/<id>/`, the placement route, the ban routes and `POST /api/admin/participants/<id>/verification/` |

The full route list is in [API.md](API.md).

The users pages (#54):

| Part | Behaviour |
|---|---|
| Nav | Staff get a second admin pill, "Utilisateurs" (`nav.adminUsers`) |
| Dashboard | A "Tableau de bord" grid of nine cards (icon, label, count) above the filters and the list: users (the large card), users banned from the site, open events, closed events, sign-ups going / waiting / not going / refused, event bans. The cards are `DASHBOARD_CARDS` in `js/pages/admin-participants.js`. The counts come from `GET /api/admin/dashboard/`, see [API.md](API.md) |
| List filter | The event select defaults to `closestEvent()` in `js/ui/event-defaults.js`: the next open event, else the event closest to today |
| Statut column | A site-wide ban ("Banni du site"), else the user's status in the chosen event as a chip (Vient, En attente, Ne vient pas, Refusé, Banni, Non inscrit), else "Actif". The chip comes from `event_status` in the list answer (`EVENT_CHIPS` in `js/pages/admin-participants.js`) |
| Rules | The event select is always on and `event_id` is always sent when one is chosen. The server decides the filter rules, see [API.md](API.md) |
| Paging | Reuses the `playlist.prev`, `playlist.next` and `playlist.pageInfo` strings |
| Detail | The user's events, each with a placement select and a per-event ban, a site-wide ban, and a delete behind a confirmation dialog (`<dialog>`, not `confirm()`). Both pages follow the Stitch exports in `design/html/` |

The song player (#81), on `playlist.html`:

- The play control on a song row plays that song's YouTube video in the official embedded player, under the row. The server does not fetch the video.
- `js/ui/song-player.js` decides what plays, with no DOM: one song at a time, pause and resume on the same song, a link that is not YouTube never reaches the player, and a video that cannot play shows a message on its row.
- `js/ui/youtube-driver.js` wraps the YouTube IFrame Player API. The API script loads from youtube.com at the first press on play, never when the page opens, because it gives Google the person's IP address (#97). If YouTube has not answered after 10 seconds, the row says so and the next press tries again. A press to pause while it loads is remembered. When a phone blocks the start, the row shows play again. The driver runs only in the browser.
- Reloading the song list stops playback, because the rows are replaced.
- Tests: `scripts/player.test.mjs` (the controller). The driver is checked in the browser only, by `scripts/design-system.e2e.mjs`, with a stand-in for YouTube's script.

The verification page (#56):

```mermaid
flowchart TD
  Any[any signed-in page] --> Boot[ui.boot]
  Boot --> Me[GET /api/me/]
  Me -->|is_verified false| Verify[verify.html]
  Verify --> Form[email form]
  Form -->|POST verification| Dialog[code dialog]
  Dialog -->|POST confirm, 204| Events[events.html]
  Dialog -->|resend| Form
```

| Part | Behaviour |
|---|---|
| Redirect | `boot()` sends an account with `is_verified === false` to `verify.html`. `bootVerify()` does the reverse: a verified account on `verify.html` goes to `events.html` |
| Form | One email field (`autocomplete="email"`) with the line that the address is used once and not saved. Only the `channels` the API lists are offered, and an empty list shows the unavailable message |
| Dialog | A native `<dialog>` opened with `showModal()`. Escape is refused (`cancel` is prevented, and a `close` that was not ours reopens it, because some browsers close on a second Escape). The way out is the buttons inside |
| Code field | `inputmode="numeric"`, `autocomplete="one-time-code"`, six digits. The 6-digit check only enables the button, the server still decides |
| Resend | A countdown from `resend_at`, and "Envois restants" from `resends_left`. With none left the button gives way to the admin message. The last code still works until it expires |
| Address | Kept in a page variable only, because the server stores none. After a reload the person types it again |
| Reload | A live code (`expires_at` in the future) reopens the dialog |
| Help | "Un problème ? Contactez un administrateur…" with a button that asks `/api/me/` again and goes on when an admin has validated the account. Built once by `fillHelp()` and used in the page and the dialog |
| Design | Follows the Stitch exports for the email form, the code dialog and the no-way-to-send screen (see [design/README.md](../frontend/design/README.md)). Notes are an icon and a text (`.note`, with `--error` and `--banner`), buttons in the dialog are full width, and "ask an admin" has a `--primary` variant for the screen where no code can be sent |
| Errors | `js/verification.js` maps the API `code` to a text key (`errorKey`). A 429 is not a distinct `kind` in `api.js`, so the page reads `err.code`, never the status |
| Admin | The users list has a "Non vérifié" chip and an `unverified` filter. The user page has a "Vérification" panel with a "Valider le compte" button, shown only while the account is unverified |

The pure parts (error codes, countdown, resend state, code shape) are in `js/verification.js` with no DOM,
so `scripts/verification.test.mjs` runs them in node.

The API base is chosen by host in `js/config.js` (`apiBaseFor`): the dev static site uses the dev API, the production
static site (`pykaraoke.onrender.com`) uses the production API (`pykaraoke-prod.onrender.com`), and any other host
uses `http://localhost:8000`. A new deployed static host must be added to that map, or it will call localhost.

Preview mode (for an IDE preview with no backend): open a page with `?preview=1` and it skips sign-in and
answers the API from sample data in `js/dev/preview.js`; `?preview=0` turns it off. It is kept for the browser tab
(`sessionStorage`), and `previewEnabled()` in `js/config.js` refuses it on the deployed hosts. Only the header and
the two admin users pages and `verify.html` have sample data; any other route shows a 404 message. On `verify.html`
only, `/api/me/` says the caller is not verified, because any other page would send them there. Open
`verify.html?preview=1` directly: `sign-in.html` is public and ignores preview. Writes succeed and change nothing.
The server still checks every real request, so this changes what a page shows, not what anyone may do.

The create form on `admin/events.html` starts with the API defaults: title, place, seats and length are
`value` attributes, and `js/ui/event-defaults.js` sets the start to the coming Saturday at 18h00 in the
browser's time as the input's `defaultValue`, so a reset brings it back. The API computes the same
start in Paris time when the field is left out, so the two differ for a browser outside that zone.

The place is shown as a link by `js/ui/place-link.js` when it is an http(s) address, opening in a new tab
with `rel="noopener noreferrer"`. Any other text, `javascript:` included, stays plain text. The event
list cards are links themselves, so they show the place as text.

The password reset pages (#59):

| Part | Behaviour |
|---|---|
| Forgot page | Pseudo and email. After submit the form goes and one neutral line stays, whatever the account. The language sent is the page's current language |
| Reset page | Reads `#token=` from the fragment and removes the fragment with `history.replaceState` before the page calls the API. `<meta name="referrer" content="no-referrer">` stops a referrer. The token goes only in the body of the confirm call |
| Invalid link | An unreadable link, or a `400 invalid_token`, hides the form and shows a link to ask for a new one |
| Weak password | `400 invalid_password` keeps the form, because the link is still live. The checklist is the sign-up one (`js/password.js`) |
| Sign-in | `?reason=password-reset` shows the "Mot de passe modifié" notice |
| Admin | The users page status filter has "Demandes de mot de passe". A notice above the filters counts the waiting requests and opens that view. Accept and refuse remove the row (`js/pages/admin-reset-requests.js`) |
| Pure parts | `js/password-reset.js` reads the token and maps the error codes. `scripts/password-reset.test.mjs` runs them in node |

## How a page works

Every signed-in page does the same three steps: start up, call the API, render.

```mermaid
flowchart TD
  Page[js/pages/*.js] --> Boot[ui.boot]
  Boot --> Lang[i18n.initLang]
  Boot --> Check{isSignedIn?}
  Check -->|no| SignIn[sign-in.html]
  Check -->|yes| Me[api GET /api/me/]
  Me --> Shell[site header and footer]
  Page --> Api[api.api]
  Api -->|401| Refresh[refresh once, retry]
  Refresh -->|refused, 400 or 401| Ended[clear tokens, sign-in.html?reason=session-expired]
  Refresh -->|network or 5xx| Kept[keep tokens, show the outage]
  Me -->|network, 502, 503, 504, 500| Down[unavailable.html?reason=&next=]
```

- **`api.js`** is the only place that calls `fetch`. It sends the Bearer token, renews it once on a
  401 (parallel 401s share one renewal, because the refresh token rotates), and throws an
  `ApiError` with a `kind` (`validation`, `unauthorized`, `forbidden`, `notFound`, `conflict`,
  `unavailable`, `server`, `network`) and the response body. A 401 on a request made with `auth: false` (sign-in,
  sign-up) is a wrong password, not an expired session, so it does not renew.
- **Waiting for the server (#92, #100).** Render puts the API to sleep after 15 minutes idle, and refuses parallel
  calls with a 429 while it wakes. So when the API has not answered for 10 minutes, one request goes first and the
  others wait for its answer. Any answer of the API lets them go, a 401 included. With none, the first request is sent
  again (after 3 s, 6 s, then every 10 s). It gives up after 120 s, or at once with no connection, and the outage
  screens below take over.
  - **Who goes first:** a GET, or a sign-in (`repeatable: true`), because sending them twice changes nothing. Before
    any other write and before a token renewal, `api.js` sends `GET /api/me/` without a token.
  - **Opening a page sends nothing just to wake the server**, so the first sign-in after a quiet time can take up to
    2 minutes.
  - **The frontend never calls `/health/`.** Some content blockers refuse it (`ERR_BLOCKED_BY_CONTENT_BLOCKER`).
    Before #100 every request waited for that check, so nobody with such a blocker could sign in.
- **Saved data first (#92).** See [Saved data](#saved-data).
- **Outages (#61).** `unavailable` is a 502, 503 or 504, or a 429 with no `code` (Render's own). `network` is a request that got no answer; its
  `offline` flag is set when the browser reports no connection. `server` is a 500. Every request has a 120 s
  timeout. A GET that fails with `network` or `unavailable` is retried twice (after 1 s and 3 s); a write
  (POST, PATCH, DELETE) is never retried, because a lost answer could mean the write happened. A request
  open after 4 s shows a "the server is waking up" line. The numbers are in `js/config.js`.
- **Leaving during a renewal (#92).** Saved data can be clicked before the session is renewed, and leaving would lose
  the new tokens. So `boot()` makes links wait until the renewal ends. Two tabs never renew together (`navigator.locks`).
- **No sign-out on an outage.** A refresh is refused only by a 400 or 401 from the refresh route, and only
  then does the session end. A network error or a 5xx keeps the tokens and reports the outage.
- **The unavailable page.** `boot()`, `bootVerify()` and `bootPublic()` send the person to
  `unavailable.html?reason=waking|down|offline|error&next=<page>` when `/api/me/` cannot be reached. The
  page shows one of four screens, polls `GET /api/me/` without a token (at 3 s, 6 s, then every 10 s, for 3 minutes) and
  returns to `next` when the API answers, even with a refusal. `next` must be a known page name (`safeNext` in
  `ui/feedback.js`), never a URL, so the page cannot be used as an open redirect.
- **In place (#61).** A page whose data load fails with an outage does not leave the page. `showOutagePanel(err, load)`
  in `ui/feedback.js` hides the page body, keeps the header, and shows the same words as the screen above with a
  retry button that runs `load` again. Writes and forms keep their inline message. A refusal (403, 404) is not an
  outage and keeps its message. `verify.html` does not use the panel yet.
- **`session.js`** keeps the token pair in `localStorage` under `pykaraoke.tokens`. `startSession()` is a sign-in and
  `clearSession()` the end of one: both erase the saved data.
- **`ui/`** holds the shared pieces, one module per job. Import a name from the module that
  defines it; there is no index module.

  | Module | Holds |
  |---|---|
  | `dom.js` | `pageUrl`, `queryParam`, `el`, `span`, `actionButton`, status chips |
  | `layout.js` | `boot()`, `bootVerify()`, `bootPublic()`, the site header (brand, pill navigation, language and theme buttons, account menu, drawer below 56rem) and footer |
  | `theme.js` | light and dark |
  | `format.js` | `formatDate`, `formatDay`, `formatTime`, `formatCountdown`, `formatSpan`, `formatDuration` (`m:ss`) |
  | `feedback.js` | inline messages, error mapping, `refuseNonStaff`, toasts (an `aria-live` region), the native `<dialog>` helper that returns focus |

- **`icons.js`** draws the outline icons as inline SVG, built with DOM calls. No icon font and no
  network request. Static pages mark a spot with `data-icon="name"`.
- **Admin pages** call `refuseNonStaff()`. A non-staff visitor sees "Page introuvable", then goes
  to `events.html` after 2 seconds. Every refusal on an admin page shows that same text, never a
  401 or 403 message.
- **Pages** own their DOM and nothing else. `playlist.js` uses `playlist-duets.js` for duet
  requests and the inbox, so each module stays near 150 lines.

## Safe rendering

User data (pseudos, titles, places, URLs) is written with `textContent` or created element by
element. No page uses `innerHTML`. `npm test` checks that no page calls `fetch` directly.

## Languages

- The strings are keys in `locales/fr.json` (the source) and `locales/ja.json`. Both files must
  have the same keys.
- Pages mark static text with `data-i18n="key"`, and attributes with
  `data-i18n-attr="aria-label:key"`. Code calls `t('key', { name: value })`.
- Locale files load through JSON import attributes, not `fetch`, so the API wrapper stays the
  only fetch. That needs Chrome 123+, Safari 17.2+ or Firefox 139+.
- The language choice is saved in `localStorage` under `pykaraoke.lang`. The switch button reloads
  the page.
- `npm run i18n` (`scripts/check-i18n.mjs`) fails when a key used in the code or the pages is missing
  from either file, or when the two files differ. Keys built at run time (`placement.*`,
  `intent.*`, `error.*`) are listed in the script, so add a value there too.

## Tokens and themes

`css/tokens.css` is written by hand from the v2 spec, `frontend/design/pykaraoke_design_system_v2_foundations_specs.md`
(§1.1 colour, §1.4 spacing, radius, elevation and motion). There is no generator: `make-tokens.mjs` was retired in #70.

Type (§1.3) is seven roles in `css/base.css`: display, headline, title, body, label, caption and mono. Sizes switch
at 56rem. The fonts are self-hosted under `frontend/fonts/` with their licence files: Plus Jakarta Sans for
display and headings, IBM Plex Sans for the rest, IBM Plex Mono for figures.

- Each colour role has a light value, a dark value for the system setting, and a dark value for
  `data-theme="dark"`. `data-theme="light"` on `<html>` overrides the system setting.
- The Material names (`--md-sys-color-*`) are gone: every page and component uses the v2 roles.
- `scripts/tokens.test.mjs` checks the values against the spec's colour table, checks every pair of
  the contrast table, and fails if a hex value appears in `base.css` or `components.css`.

## Saved data

`events.html`, `event.html`, `history.html` and `playlist.html` show what the API last answered, then the live data.

```mermaid
flowchart LR
  Page -->|read with saved data| Cache[data-cache.js]
  Cache -->|draw at once| Screen
  Page -->|read live| Api[api.js]
  Api -->|draw if it changed| Screen
  Api -->|save listed reads| Cache
```

| Part | Job |
|---|---|
| `js/data-cache.js` | Which reads are kept (an allow-list), for how long, and when they are erased. [SECURITY.md](SECURITY.md#saved-data-in-the-browser) has the reasons |
| `js/ui/saved-view.js` | `showSavedThenLive({ read, draw }, error)`. `read(get)` returns the page's data and must ask for every path through `get`; `draw(data)` puts it on screen |
| `boot()` | Draws the header from the saved profile and checks the live one behind it. Admin pages wait for the live profile |

- After one second without the live answer, a line says how old the data is. If the live load fails, the data
  stays and the line offers a retry.
- **A redraw must not undo what the person is doing.** `event.js` keeps an unsaved switch or guest count, and
  `playlist.js` leaves the same song list alone, so a playing song goes on.
- A successful change erases the saved reads it made wrong, and the page reads them again.
- A page opened with no internet at all still fails: there is no service worker, because the static site never sleeps.

## Changes sent later

A participant's changes go through a queue, the outbox (#93): saved in the browser first, then sent in order.

```mermaid
flowchart LR
  Page -->|submit| Box[outbox.js<br/>saved first]
  Box -->|server awake, in order| Api[api.js]
  Api -->|answer within 4 s| Page
  Api -->|answer later| Gone[leaves the queue, page reads again]
  Api -->|refused later| Strip[kept in the strip with its reason]
  Api -->|no answer| Box
```

| Part | Job |
|---|---|
| `js/outbox.js` | The queue. `KINDS` lists the seven changes it takes: sign up, intent and guests, add, edit and delete a song, ask for and answer a duet. Everything else calls `api()` directly |
| `js/ui/outbox-strip.js` | The strip under the header (how many wait, what was refused), the "En attente d'envoi" chip, the question before signing out |

- **`submit()`** resolves `{ sent: true, data }`, or `{ sent: false }` after 4 seconds or an outage. A refusal within
  that time is thrown as `api()` throws it, so an awake server changes nothing for the page.
- **When it is sent:** when a page opens, when the connection returns, when the tab becomes visible, and every 60
  seconds while something waits. Never with no page open: iPhone and Firefox cannot, so the texts do not promise it.
- **Sent once:** one tab sends at a time (`navigator.locks`). When an answer was lost and the resend gets a 404 or
  409, the queue reads the current state to tell "it worked the first time" from a refusal.
- **A newer sign-up change replaces the older one** for the same event, unless the older one may have arrived.
- **A change belongs to one account**, known by the id in its token, read as the page loads. When someone else signs in
  or the person signs out in another tab, the page queues and sends nothing more, and reloads at its next change.
- **Full storage:** the change is sent directly, or refused when an older one still waits, so the order holds.
- **No answer keeps a change first in line.** Any other error, a 500 included, is a refusal: it goes to the strip and
  the next change is sent.
- **Nothing waiting is shown as decided.** The server places people with the time the request arrives, so a waiting
  sign-up has no placement.
- `watchOutbox({ redraw, reload })` tells a page when to draw the waiting changes, and when to read the server again.

## Testing

| Check | Command | What it covers |
|---|---|---|
| Unit tests | `npm test` (in `frontend/`) | `api.js`: Bearer, renewal, sign-out, error mapping, outage kinds, retries, timeout, the no-sign-out rule, no `fetch` in pages. `unavailable.test.mjs`: the `next` check and the screen for each error. `i18n.js`, `ui/format.js` (dates, countdown), `session.js`, `password.js` (the five password rules), and that every page's stylesheets and scripts exist |
| Saved data | `npm test` (`data-cache.test.mjs`, `saved-view.test.mjs`) | What is kept and never kept, expiry, every case that erases it, saved then live |
| Outbox | `npm test` (`outbox.test.mjs`) | What can be queued, when it is sent, order, two tabs, lost answers, replacement, accounts |
| Keys | `npm run i18n` (in `frontend/`) | Keys used in code and pages exist in both locales |
| Browser | `npm run e2e` (in `frontend/`) | `verify.html` and the admin validation UI, and `unavailable.html` (the four screens, focus, 320px layout, the return to `next`, the redirects from a real page), and the saved data, the sign-in and the waiting changes while the server sleeps (`offline.e2e.mjs`, #92, #93 and #100), in headless Chrome, against a mock API. See below |
| Tokens | `npm test` (`scripts/tokens.test.mjs`) | The v2 colour table, contrast of every pair, spacing, radius, elevation, motion, no hex in components |
| Gate | `make check` | Repository lint and tests (the frontend is not part of the Python tests) |

The pages were also opened in headless Chrome against a mock API, outside the repository: events,
event detail, playlist, sign-in, sign-up, history and an admin page, in French and Japanese, dark
and light, with the phone drawer, the account menu and the cancel dialog open. That run found a
bug that unit tests had missed (the admin pages pointed at the wrong script path), which
`scripts/paths.test.mjs` now guards. That mock is not kept in the repo.

`scripts/verify-page.e2e.mjs` (#56) is kept. It starts a static server and a mock API, drives Chrome over
the DevTools pipe (nothing to install) and prints one PASS or FAIL per check. It covers what the node tests
cannot: Escape keeping the dialog open, the resend countdown, a reload reopening a live code, the
redirects, the screens for no re-send left and for no way to receive a code, and the admin chip, filter and
validate button. It is not in `npm test` because it needs Chrome and takes about 40 seconds. Set
`CHROME_PATH` when Chrome is not in a usual place, and pass `-- --shots <dir>` to save screenshots. A check
that passes first time proves little: break the page on purpose (remove the Escape handlers in
`verify.js`) and see it fail.

Still to do, from the Tests checklist in issue #43: a browser run of every page against
`make dev` with no console errors, and the full sign-up to duet flow.

`scripts/design-system.e2e.mjs` (#70) is the design run. It starts with the spec: it reads the colour,
contrast and type tables from the v2 spec and checks the page's values against them. Then it visits every
page at 320, 390, 768 and 1280px, light and dark, French and Japanese, and checks: no horizontal scroll
outside `.table-scroll`, no clipped text at 200%, 48px targets, visible focus in both themes, every status
chip with an icon and a label, reduced motion, the three fonts from `fonts/` with no outside request, the
h1 size per breakpoint, every dialog `aria-modal="true"`, every error `role="alert"`, and the drawer and
progress values at run time. It also checks that opening any page contacts no outside site, and that the playlist
contacts YouTube only on play (#97). It is not in `npm test`: it needs Chrome.

## Decisions and known gaps

| Topic | What was decided | Why |
|---|---|---|
| Tokens in `localStorage` | Accepted, documented in [SECURITY.md](SECURITY.md) | `HttpOnly` cookies need CSRF protection on every call; not in this issue |
| Fonts | Self-hosted Plus Jakarta Sans, IBM Plex Sans and IBM Plex Mono (#70) | The spec names these families. No external request, so nothing leaves the machine |
| Admin roster (#70) | No "Bannis" filter and no "Banni" status | The roster rows carry no ban state. Unban stays on the participant page |
| Switch (`role="switch"`) | The event page's "Je viens", in place of the two-button control, as in the export | The browser run checks its role, `aria-checked` and the click |
| "Cancel" on an event | Sets intent to `not_going` | The API has no delete route for a sign-up |
| Duet "pending" | Kept in memory for the session | No endpoint lists the duets a caller already sent |
| Sign-up conflict | Shows a translated message | The server's `detail` is English unless a language is requested, and the frontend sends no `Accept-Language` |
| Inbox | Hidden for a caller with no song in the event | The API answers 403 there |
| `co_singers` | Read as strings or objects with `pseudo` | The shape was not in the API docs; check it against a real response |
| Japanese | First draft | Needs a native review before release |
| Design references | The Stitch HTML exports only, no screenshots | Visual checks compare against the exports. The exports load CDN assets, so the pages are rebuilt, not copied |
| Password rules | The five rules of the API: 8 to 24 characters, upper case, lower case, digit, special character | `js/password.js` mirrors `domain/karaoke/rules/account_rules.py`. The server still has the final say |
| Verification error text | Literal keys in `js/verification.js` (`ERROR_KEYS`), not built at run time | `npm run i18n` only sees literal keys, so a built key would pass the check and be missing |
| Page title | Set through `data-i18n` after the locale loads | Until then the browser shows the default title in the HTML (`pykaraoke`) |

## See also

- [SECURITY.md](SECURITY.md): tokens in the browser, the trade-off and the renewal rule
- [API.md](API.md): every route the pages call
- [ARCHITECTURE.md](ARCHITECTURE.md): where the frontend sits next to the Django apps
