# Design references

This folder is reference material only. No page links to it, and it is not deployed.

| Folder | What it holds | Status |
|---|---|---|
| `pykaraoke_design_system.md` | Material 3 tokens, type scale, spacing, shapes and motion, seeded from `#CAF7F9` | Source for `css/tokens.css` and `css/base.css` |
| `html/` | Stitch HTML exports, one per screen and width | 6 exports |
| `screens/` | Stitch screenshots, used for the 320, 768 and 1280px comparison | **Empty.** Add the PNGs here to run the visual check |

## Screen to export to page

Each page in the frontend is listed with its Stitch export, if any, and the API routes it calls.
A page marked "no reference" has no Stitch export; it follows the design system only.

| Page | Screen in `screens/` | Export in `html/` | Endpoints |
|---|---|---|---|
| `index.html` | no reference | no reference | none (redirects) |
| `sign-in.html` | no reference | no reference | `POST /sign-in/` |
| `sign-up.html` | no reference | no reference | `POST /sign-up/` |
| `events.html` | events, mobile | `events_web_mobile.html` | `GET /api/events/`, `GET /api/me/participations/` |
| `events.html` | events, desktop | `events_web_desktop.html` | same as above |
| `event.html` | event detail, mobile | `event_detail_web_mobile.html` | `GET /api/events/<id>/`, `GET` / `POST` / `PATCH /api/events/<id>/participation/` |
| `event.html` | event detail, desktop | `event_detail_web_desktop.html` | same as above |
| `playlist.html` | playlist, mobile | `playlist_web_mobile.html` | `GET /api/events/<id>/`, `GET /api/events/<id>/playlist/budget/`, `GET` / `POST /api/events/<id>/playlist/`, `PATCH` / `DELETE /api/events/<id>/playlist/<song_id>/`, `POST /api/events/<id>/playlist/<song_id>/duet-requests/`, `GET` / `PATCH /api/events/<id>/playlist/duet-requests/...` |
| `playlist.html` | playlist, desktop | `playlist_web_desktop.html` | same as above |
| `history.html` | no reference | no reference | `GET /api/me/participations/` |
| `admin/events.html` | no reference | no reference | `GET` / `POST /api/admin/events/`, `DELETE /api/admin/events/<id>/` |
| `admin/roster.html` | no reference | no reference | `GET /api/admin/events/<id>/participations/`, `PATCH .../participations/<participant_id>/` |
| `admin/participant.html` | no reference | no reference | `GET /api/admin/participants/<id>/history/`, `POST` / `DELETE /api/admin/participants/<id>/bans/`, `GET /api/admin/events/` |

Every signed-in page also calls `GET /api/me/` once, at start-up, for the name and the staff flag.

The Stitch titles of the exports are in Stitch's own naming: "Événements", "Détail de l'événement"
and "Playlist", each in a Web Desktop and a Web Mobile version.

## Coverage

- Pages with a Stitch export: 3 of 9 (events, event detail and playlist, each at two widths).
- Pages with no reference: 6 of 9. They are built from the design system alone, so their layout
  is checked against the Material 3 rules in `pykaraoke_design_system.md`, not against a screen.
- Screenshots: 0 of 6 expected. Until PNGs are added to `screens/`, the 320, 768 and 1280px
  comparison in the Tests checklist cannot be done.

## Adding a screen

1. Save the screenshot in `screens/` at the width it was designed for, named after the page and
   the width, for example `events-mobile.png`.
2. Update the row for that page in the table above, pointing to the export in `html/`.
3. If the export is new, add it to `html/` and to the table. Do not link it from a page.
