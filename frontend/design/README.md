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
| `verify.html` | `pykaraoke_v_rifier_compte_email_mobile_360.html`, `..._desktop_1280.html` (the email form), `pykaraoke_saisissez_votre_code_mobile_360.html`, `..._desktop_1280.html` (the code dialog), `pykaraoke_envoi_indisponible_mobile_360.html`, `..._desktop_1280.html` (no way to send a code) | `GET /api/me/`, `GET` / `POST /api/me/verification/`, `POST /api/me/verification/confirm/` |
| `events.html` | `events_web_mobile.html`, `events_web_desktop.html` | `GET /api/events/`, `GET /api/me/participations/` |
| `event.html` | `event_detail_web_mobile.html`, `event_detail_web_desktop.html` | `GET /api/events/<id>/`, `GET` / `POST` / `PATCH /api/events/<id>/participation/` |
| `playlist.html` | `playlist_web_mobile.html`, `playlist_web_desktop.html` | `GET /api/events/<id>/`, the playlist, budget, duet and inbox routes |
| `history.html` | no reference | `GET /api/me/participations/` |
| `admin/events.html` | no reference | `GET` / `POST /api/admin/events/`, `DELETE /api/admin/events/<id>/` |
| `admin/roster.html` | no reference | `GET /api/admin/events/<id>/participations/`, `PATCH .../participations/<participant_id>/` |
| `admin/participants.html` | `pykaraoke_admin_utilisateurs_mobile_360.html`, `..._tablet_768.html`, `..._desktop_1280.html` | `GET /api/admin/dashboard/`, `GET /api/admin/participants/`, `GET /api/admin/events/` |
| `admin/participant.html` | `pykaraoke_admin_participant_mobile_360.html`, `..._desktop_1280.html` | `GET` / `DELETE /api/admin/participants/<id>/`, `POST` / `DELETE /api/admin/participants/<id>/bans/`, `PATCH /api/admin/events/<id>/participations/<participant_id>/`, `GET /api/admin/events/` |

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
- **Verification page.** The three states are one page, `verify.html`: the form, the dialog over it, and the "no way to send" screen. The dialog is a native `<dialog>` opened with `showModal()`, so Escape is refused in script, and "Changer d'adresse" is a button that closes it, not the export's link. The placeholder (`prenom@exemple.fr`) is a string in both locales. The mail badge is shown on the form and hidden on the unavailable screen, as in the exports. Fonts and icons differ as above.
- **Admin users pages.** The exports show a search placeholder and sample rows; the pages fill rows from the API. The
  export's search is client-side; the page sends `search`, `status` and `event_id` to the API, which filters and counts.
  Where the export lets a long title run on one line, the first table column wraps so the last column stays visible.
  The users list has no "Actions" column: the whole row opens the user (the pseudo is the link), and a "Statut" column
  (Actif or Banni du site) replaces it, as the design owner asked.
- **Seats.** The exports show "14 / 18 places" and an occupancy meter. The participant API returns
  only the capacity (`seats_taken` is admin-only), so the pages show "18 places" and no meter.
  The "Qui vient ?" card is not built: the participant list is not in the API yet.
- **Playlist rows.** The exports show a planned start time per song. The API does not return one,
  so a row shows the owner and the length only.
- **Guests.** The exports cap guests at the seats left. The API does not give the seats left, so
  the stepper stops at 3 (the API limit per member), and a 409 on save shows the "not enough seats" message.

## Coverage

- Pages with an export: 7 of 11 (sign-up, events, event detail, playlist, verify, and the two admin users pages).
- Pages with no reference: 4 of 11 (sign-in, history, admin events, admin roster). They follow the design system only.
- `pykaraoke_admin_component_sheet.html` is a reference for the admin components (chips, buttons, select, pager, toast, dialog) and belongs to no single page.
- The comparison at 320, 768 and 1280px is done against the HTML exports, rendered in a browser,
  not against screenshots.

## Adding an export

1. Save the Stitch export in `html/`, named after the screen and the width, for example
   `events_web_mobile.html`.
2. Add it to the table above, against its page.
3. Do not link it from a page. The page is rebuilt from the export with the design system classes.
