# Design references

This folder is reference material only. No page links to it, and it is not deployed.

| Path | What it holds | Used for |
|---|---|---|
| `pykaraoke_design_system.md` | Material 3 tokens, type scale, spacing, shapes and motion, seeded from `#CAF7F9` | Source for `css/tokens.css` and `css/base.css` |
| `html/` | Stitch HTML exports, one per screen and width | The layout and wording of each page, rebuilt with our own classes |

The exports load Tailwind and Google Fonts from CDNs and their icons from a font. The pages do
not: they use `css/` and plain text, so the markup is rebuilt, not copied.

## Page to export

| Page | Export in `html/` | Endpoints |
|---|---|---|
| `index.html` | no reference | none (redirects) |
| `sign-in.html` | no reference | `POST /sign-in/` |
| `sign-up.html` | `create_account_web_mobile.html`, `create_account_web_desktop.html` | `POST /sign-up/` |
| `events.html` | `events_web_mobile.html`, `events_web_desktop.html` | `GET /api/events/`, `GET /api/me/participations/` |
| `event.html` | `event_detail_web_mobile.html`, `event_detail_web_desktop.html` | `GET /api/events/<id>/`, `GET` / `POST` / `PATCH /api/events/<id>/participation/` |
| `playlist.html` | `playlist_web_mobile.html`, `playlist_web_desktop.html` | `GET /api/events/<id>/`, the playlist, budget, duet and inbox routes |
| `history.html` | no reference | `GET /api/me/participations/` |
| `admin/events.html` | no reference | `GET` / `POST /api/admin/events/`, `DELETE /api/admin/events/<id>/` |
| `admin/roster.html` | no reference | `GET /api/admin/events/<id>/participations/`, `PATCH .../participations/<participant_id>/` |
| `admin/participant.html` | no reference | `GET /api/admin/participants/<id>/history/`, `POST` / `DELETE /api/admin/participants/<id>/bans/`, `GET /api/admin/events/` |

Every signed-in page also calls `GET /api/me/` once, at start-up, for the name and the staff flag.

## Differences from the exports

- **Password rules.** The sign-up checklist shows the five rules of the export, and they match the
  API: 8 to 128 characters, an upper case letter, a lower case letter, a digit and a special
  character.
- **Fonts.** The exports use Alata and Instrument Sans. The pages use the system font stack, as
  Requirement 3 of #43 asks.
- **Icons.** The exports use Material Symbols from Google Fonts. The pages draw similar outline
  icons as inline SVG (`js/icons.js`), so nothing is loaded from a CDN.
- **Header.** The pages follow the exports: brand, pill navigation, language, theme, and an account
  menu with sign-out; on phones a menu button opens a drawer. Navigation pills are 48px high, not
  the 40px of the desktop export, to keep the 48px touch target.
- **Seats.** The exports show "14 / 18 places" and an occupancy meter. The participant API returns
  only the capacity (`seats_taken` is admin-only), so the pages show "18 places" and no meter.
  The "Qui vient ?" card is the placeholder the export itself shows.
- **Playlist rows.** The exports show a planned start time per song. The API does not return one,
  so a row shows the owner and the length only.
- **Guests.** The exports cap guests at the seats left. The API does not give the seats left, so
  the stepper has no cap and a 409 on save shows the "not enough seats" message.

## Coverage

- Pages with an export: 4 of 9 (sign-up, events, event detail and playlist, at two widths each).
- Pages with no reference: 5 of 9. They follow the design system only.
- The comparison at 320, 768 and 1280px is done against the HTML exports, rendered in a browser,
  not against screenshots.

## Adding an export

1. Save the Stitch export in `html/`, named after the screen and the width, for example
   `events_web_mobile.html`.
2. Add it to the table above, against its page.
3. Do not link it from a page. The page is rebuilt from the export with the design system classes.
