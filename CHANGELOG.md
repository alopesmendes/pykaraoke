# Changelog

All notable changes to this project are documented here.

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Entries are written for someone **using** the site, not for someone reading the diff.

## [Unreleased]

### Added
- You can sign up, change your guests, and add or change songs while the server is asleep (#93). The change shows "En attente d'envoi" and is sent when the server answers, as long as a page of the site is open. If it is refused, a strip under the header says why. Signing out with unsent changes asks first.
- Events, event, history and playlist pages show what you last saw at once, with its date, when the server is asleep (#92). They update by themselves when it answers. This copy is used for up to 7 days, and signing out erases it.
- The site answers quickly from 08:00 to 01:00 (Paris time) (#91): an outside job keeps it awake, so the first visitor no longer waits up to a minute. At night it still sleeps. The same job sends the admin an email when the site stops answering.
- Admin (#82): change how many seats an event has, from its participants page, without deleting it and losing its sign-ups. Lowering never moves anyone, and is refused if it would drop below the seats already taken. Raising gives the new seats to the waiting list by sign-up priority, once the sign-up deadline has passed. Before the deadline, a change to the capacity also changes each singer's playlist time share, since the share is the event length divided by the capacity.
- Admin participants page (#82): the capacity sits in the "Places prises" panel, with the count, the progress bar and a field to change it. On a phone, each participant is a card instead of a scrolling table.
- Playlist (#81): the play control on a song plays its YouTube or YouTube Music video in the embedded player under the row. One song plays at a time, and a video that cannot play shows a message on its row.
- Events: each card and the event page show the seats taken (accepted participants and their guests) out of the
  capacity, with a bar and the seats left. The list and the detail routes return `seats_taken`.
- Event roster: each row shows the participant's role, and a guest row has no ban button. A guest cannot be
  banned by the API (409): a guest is cancelled on the sheet with "Annulé".
- Users list: a Rôle column and a role filter (participant, admin, guest), as in the export.
- Guests (#89): resetting an evening's form in the sheet now also removes that evening's guests from the site, so the site matches the sheet. A guest left with no evening is deleted. Site sign-ups are kept.
- Guests (#87): the sign-up sheet reaches the site by itself. The sheet's script pushes each evening's rows after every form response and every change to its status, invites or pseudo, and again every 5 minutes for any push that failed. An evening already past is never pushed. The import route takes the script's sync token, and no admin login.
- Guests (#75): an admin imports the sign-up sheet of one evening as a CSV file. A confirmed row with no seat left goes to the waiting list. The import creates the
  evening if it does not exist yet, then a guest for each pseudo who answered, and their place for that
  evening. A guest signs in with the pseudo only, through `POST /sign-in/guest/`, and sees only the
  evenings they are linked to, and are refused every other event route (404). A guest is deleted once their
  latest evening is over, by the deadline run `place_due_events` (no scheduler yet). The migration stops if
  a role already repeats a pseudo, ignoring case. Guests sign in from
  `sign-in.html` with the pseudo only. The import takes the sheet's CSV export (one table per section, with its title and summary) or a JSON row
  list. A response id may be up to 128 characters. Re-importing the
  same sheet changes nothing twice. The import answers with a count per outcome and the rows it refused.
- Forgot password: ask for a reset with your pseudo and email. An admin reviews the request, then a link is
  emailed to you. It works once and lasts 30 minutes. Resetting your password ends every session you have open.
- Admins see the pending reset requests under "Demandes de mot de passe" in the users list, with accept and
  refuse buttons. A notice above the filters shows how many are waiting.
- A server error (500 or 503) now leaves a trace in the hosting logs: the route, the type of error and
  where it was raised, with no personal data.
- A database outage answers `503` JSON (`code: service_unavailable`, `Retry-After: 30`) instead of Django's HTML 500
  page, so the frontend shows the unavailable screen (#61).
- A 404 page for unknown addresses, in French and Japanese, with a way back to the home page (#61).
- Error pages for an API that cannot answer (#61). A request that gets no answer, a 502, 503 or 504 or a 500 no longer
  leaves a blank page or a surprise sign-out. The new `unavailable.html` says whether the server is waking up, is
  temporarily unavailable, is offline, or hit an unexpected error, polls `/health/` and returns to the page the
  person was on. Reads are retried silently; writes are never retried. A request open for 4 seconds shows a
  "waking up" line. An outage never signs the person out.
- Every page is rebuilt on the Late-Night Club design system v2 (#70): a warm dark and light theme that follows
  the system setting, a 320px phone layout that grows to 1280px, and the same fonts everywhere, bundled with the site.
  The event page no longer has a "Qui vient ?" panel, and guests stop at 3.
- Admin event roster (#70): seats taken out of the capacity with a progress bar, filter chips for accepted and
  waiting people, a search by pseudo or name, and a ban for the event on each row.
- The history page (#70) has filters for accepted and absent events, and each event shows its date tile and
  a Playlist or Details button. The admin events page (#70) puts the create form in two columns on a desktop,
  with a count of events and the roster and delete buttons on each row.
- On the event page, "Je viens" is a switch, as in the design export, in place of the two-button choice.
- Both databases are backed up every Sunday (`backup.yml`), encrypted and kept 30 days. Each backup is
  test-restored before it is saved (#63).
- Account verification (#56): after sign-up, a person gets a 6-digit code by email and types it in a
  window that cannot be closed with Escape. The code lasts 10 minutes, can be re-sent 3 times (60 seconds
  apart), and an account that cannot receive it can be validated by an admin ("Un problème ? Contactez un
  administrateur"). Until then an account can do nothing but verify. The email address is used once to send
  the code and is never saved. Existing accounts count as verified. Routes: `GET` and `POST
  /api/me/verification/`, `POST /api/me/verification/confirm/`, `POST
  /api/admin/participants/<id>/verification/`. `GET /api/me/` and the admin users routes gain `is_verified`,
  and every other participant route answers 403 `account_unverified` for an unverified account. French and
  Japanese strings included. Email goes through Brevo, see `docs/SETUP.md`. SMS is planned in #58.
- Admin users: a "Non vérifié" chip and an `unverified` filter in the list, and a "Valider le compte" button
  on the user page. `make_admin` also validates the account (#56).
- Frontend preview mode (`?preview=1`) now covers `verify.html` too (#56).
- Admin users list (#54): each row has `event_status` (going, waiting, not going, refused, banned or not
  signed up) for the chosen `event_id`, and the "Statut" column shows it as a chip. The event select is
  always on, and an unknown `event_id` now answers 404 whatever the status filter.
- Frontend preview mode: `?preview=1` on a page served from localhost skips sign-in and shows sample data for the
  header and the admin users pages, so they can be looked at in an IDE preview with no backend (#54).
- Admin users dashboard (#54): a page lists every account a page at a time, newest first, with a
  search on pseudo or full name and a filter by status for one night (going, not going, waiting,
  banned from the night, banned from everything). Each row shows the number of nights the person was
  accepted to. A user page shows their nights with placement, guests and ban, and lets the admin
  change a placement, ban or unban per night or site-wide, and delete the account for good. Staff
  see a second pill, "Utilisateurs", in the menu. Routes: `GET /api/admin/participants/`, and `GET`
  and `DELETE /api/admin/participants/<id>/`. French and Japanese strings included.
- Admin dashboard counts (#54): above the users list, a "Tableau de bord" row of cards shows how many
  users, users banned from the site, open and closed events, sign-ups going, waiting, not going and
  refused, and event bans there are. Banning someone from a night counts their sign-up as not going.
  Route: `GET /api/admin/dashboard/` (admin only). French and Japanese strings included.
- Deleting a user removes their sign-in, sign-ups, bans, songs and duet requests, and revokes their
  tokens. An admin cannot delete themselves or another admin (409).
- The place of a night is a link when it is a web address (a Google Maps link): click it on the event
  page or in the admin list to open it in a new tab.
- Creating a karaoke night needs almost nothing: every field but the sign-up deadline has a default.
  The title is `Karaoke`, the place is the usual map link, the start is the coming Saturday at 18h00
  (Paris time), there are 12 seats and the night lasts 3 hours. The admin form starts with the same
  values and shows them again after a reset. A value the admin enters replaces its default.
- A web interface for the karaoke nights, in French and Japanese: sign up or sign in, see the open
  events, sign up to one with your number of guests, manage the playlist and ask for duets. Staff
  get pages to create and delete events, see who is coming, change placements and ban people.
  It runs as static pages next to the API; see `docs/FRONTEND.md`.
- The site's API now tells the frontend who is signed in, which events you are in (with your
  placement and intent), and which duet requests wait on your songs. The admin event list shows the
  seats taken for each event.
- Signing in lasts: the session renews itself from the refresh token, so you are not asked to sign
  in again after ten minutes. Each renewal gives a new refresh token and the old one stops working.
- Karaoke nights: an admin creates an event with a date, a place, a number of seats, a length in
  minutes and a sign-up deadline. The deadline is the day before the event unless the admin sets
  another.
- Playlist: each going participant adds songs from a YouTube link. Its length is looked
  up and taken off the night's time. Everyone going sees the whole playlist, a page at a time, and
  only the singer who added a song can change or remove it.
- Time share: the night's length is split evenly between the singers. Before the sign-up deadline
  the split uses the number of seats; after it, the accepted, going participants. A singer may
  add a song while under their share, even if it takes them over, and cannot add more once at or
  over it. The budget shows the share, what is used and roughly how many songs fit.
- A song already in the playlist is refused, and the refusal points to the existing song. Two links
  to the same YouTube video count as the same song.
- Duets: another singer can ask to sing a song together. The owner accepts or declines. The song's
  time stays with its owner.
- Leaving the night (not going, refused or banned) removes that person's songs and duet requests
  for the events still to come.
- Friends sign up to an event, bring guests, and change their own coming or not-coming and guest
  count. Guests take a seat but need no account.
- Placement: before the deadline, sign-ups wait. At the deadline, people who missed out last time go
  first, then the rest in sign-up order. Someone who says they are not coming frees their seat for
  the next person waiting.
- Each participant sees their own placement (accepted, waiting or refused), the event's date and
  place. Once an event has started it is closed: participants no longer see it.
- Admins see the roster of an event with each guest count and the seats taken, and each
  participant's events across time. Admins can change anyone's placement.
- Admins can delete an event before it starts. Its participants and their bans go with it.
- Admins can ban a participant from everything or from one event. A global ban stops sign-in and
  any open session, and frees their seats in upcoming events. Admins can lift a ban.
- Admin role set on the server with `python manage.py make_admin <pseudo>`. The deadline run is
  `python manage.py place_due_events`.
- Guided feature sessions: `/guide [beginner|intermediate|advanced]` walks through the feature on
  the current branch one layer at a time, showing the code (you type it). `/guide ignore` implements
  it without a walkthrough. `/guide next` verifies, commits the finished step and shows the next
  one. `/guide verify` ends the session with lint, tests, Django checks, layer import rules and
  doc checks.
- Project documentation: architecture, database, API, security, epics.
- Learning checklists under `docs/learning/`, one per feature. Milestone 1 checklist added
  (app skeleton, settings split, Postgres, base template, i18n).
- Claude Code workflow: 7 skills, 5 agents, committed permissions, auto-format hook.

### Fixed
- The site works again in a browser with a content blocker (#100). Some blockers refuse one technical address, and every page, sign-in included, waited for it before sending anything. It no longer uses it.
- Signing in while the server wakes up (#100): the site keeps trying for up to 2 minutes, with your form still filled in. If the server does not answer, the message says so, and mentions your network only when you are offline.
- Playlist (#97): opening a playlist no longer contacts YouTube. Before, it gave Google your IP address even if you never pressed play. If YouTube cannot be reached, the song now says so, and you can press again.
- Accessibility (#97): the play button is 48px, the seats line of the admin participants page fits a small screen with large text, and an invalid password reset link is read out by a screen reader.
- Signing out while the session is being renewed no longer signs you back in, and two open tabs no longer sign each other out (#92).
- Admin (#85): placement and ban now take the event's lock before they read its capacity or write a seat. An admin who lowers the capacity while the deadline run is placing people can no longer end up with more people accepted than seats, and an admin's refusal can no longer be overwritten by a capacity raise that was running at the same time.
- A guest can open the event they are linked to from the list (it answered "Introuvable"). The event page is read-only for a guest, the playlist and duets are open to them as to any singer, and the profile carries the role.

### Changed
- Signed in as a participant, you now get `401` on an admin page. Before, you got a `404`. Visitors who are not signed in still get a `404`.
- Promoting someone to admin ends the sessions they already have, on every device. They sign in again to
  get the admin rights, and an old refresh token cannot renew (#74).
- Admin rights can be taken away with `python manage.py demote_admin <pseudo>`. The account's tokens stop
  working at once and it signs in again (#74).
- The Django admin shows the staff flag but cannot change it. Admin rights are given only with `make_admin` (#74).
- Every sign-in from before this release is refused once, because those tokens carry no role. Everyone
  signs in again after the deploy.
- Admin users list (#54): a row opens the user (no more "Détails" button), and a "Statut" column (Actif or
  Banni du site) replaces the "Actions" column.
- The two admin users pages (#54) follow the Stitch exports: count cards, a filter bar with a search icon,
  tables in a rounded card, a profile and a ban card side by side, and a confirmation dialog for deleting
  a user in place of the browser's `confirm()`. On a phone the pager puts the page count on its own line, so
  "Précédent" and "Suivant" no longer break mid-word (this also fixes the playlist pager).
- The site header bar is up to 80rem wide (the content stays at 64rem), and the navigation pills
  never wrap onto two lines. The row of pills starts at 56rem instead of 48rem; below that the
  menu button and drawer are used. A long pseudo is cut with an ellipsis in the account button (#54).
- `admin/participant.html` shows the user's events with placement and ban controls instead of the
  history table and the scope form (#54). The unused strings `admin.scope`, `admin.globalBan` and
  `admin.history` are removed.
- A karaoke night has at most 20 seats. Nights stored with more keep them.
- A participant brings at most 3 guests (it was 32767), and the add-guest button stops at 3. Guests
  already registered above that number are kept until the count is changed.
- The code behind the site is reorganised as ports and adapters, with one thing per file, and unused
  code removed. Nothing you see or use changes.
- A karaoke night lasts at most 6 hours (it was 24). Every way of creating an event applies the
  limit, not only the API.
- The temporary `/api/ping/` test endpoint is removed. It answered only while the API docs were on.
- `make_admin` goes through the same rules as the rest of the app. Its name and use do not change.
- Sign-up asks for a password (8 to 24 characters, with an uppercase letter, a lowercase letter, a
  digit and a special character) next to the fullname and pseudo, and sign-in
  takes the pseudo and that password. The one-time recovery code is gone, and so is its admin reset.
  Participants who signed up before this change have no password and must sign up again.
- CI is one pipeline, `ci.yml`: BUILD, LINT, TEST, ANALYSIS/SECURITY. Each stage waits for the one
  before it. Deploys are separate workflows: dev deploys after a push to master passes CI, and prod
  is a manual run with the reviewer gate that deploys even if pip-audit failed. Python 3.13 only.
- Test coverage is reported on each pull request as a comment, and the README shows a coverage badge.
- GitHub issue and pull request templates.
- Spec-driven GitHub setup: issue templates hold the spec (goal, requirements, design, open
  questions), the pull request template holds the plan (accept criteria, tests, architecture).
  Status and area labels added. The label scheme and the issue-to-draft-PR rule are in
  `docs/AI-WORKFLOW.md`.
- `karaoke` app scaffolded and registered (empty, no behaviour yet).
- Site languages: French by default, Japanese available. The browser's language picks which one
  is shown. No page is translated yet.
- Static files (CSS, JavaScript, images) are served by WhiteNoise from the app server, with no CDN
  or separate web server needed. Files are compressed and fingerprinted for caching.
- Health check at `/health/`: answers `{"status": "ok"}` without touching the database, so the
  hosting platform can tell when the site is up.
- Docker image serves on the port the host sets (`PORT`), applies migrations when it starts, and
  reports healthy once `/health/` answers.
- API documentation (OpenAPI schema and Swagger UI at `/api/docs/`), on in development only.

### Changed
- Claude Code issue flow: `/karaoke-issue-launch` reads the issue's Requirements, opens a draft PR
  through the new `issue-orchestrator` agent (which refuses issues not marked `status:ready` in the
  current milestone), and waits for the Tests checklist to be validated before writing code.
  `/commit-push-pr` marks that draft ready instead of opening a new PR.
- Settings split into `pykaraoke/settings/{base,dev,prod}.py`; `DEBUG` and the security
  block are hardcoded per environment instead of read from `DJANGO_DEBUG`.
- Every merge to `master` deploys to the development site and is tagged `vX.Y.Z-dev.N`.
  Production is deployed by hand, after a reviewer approves, and tagged `vX.Y.Z`.
- The databases move from Render to Neon, whose free plan does not expire. The development site starts
  again from empty: sign up again there (#63).
- Postgres 18 instead of 17, locally and hosted. The local Docker database starts again from empty (#63).

### Removed
- Spotify links in the playlist: only YouTube links are accepted now, and a Spotify link is
  refused like any other unsupported link. Songs already added from Spotify, and the duet requests
  on them, are deleted for good. The `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET` settings are
  no longer read.
- The workflow that built a container image and pushed it to GitHub's registry. The hosting
  platform builds the image from the repository on each deploy.

### Security
- The production server refuses to start with a JWT signing key shorter than 32 bytes. A short key
  can be guessed, and then anyone could sign tokens with any role (#74).
- Dependencies `urllib3` (2.8.0) and `virtualenv` (21.14.10) upgraded to clear 11 known
  vulnerabilities reported by `pip-audit`.

### Fixed
- Sign-up on the production site (`pykaraoke-web.onrender.com`) reached `localhost:8000` and failed with
  "Connexion impossible". The production site now talks to the production API (#66).
- `page` on the playlist and the users list is capped at 100000. A page number past the database
  integer range answered 500 instead of 400 (#54).
- Lint and security workflows failed at dependency install because `uv` picked Python 3.15. They
  now pin Python 3.13, matching the Docker image.
- Security workflow ran the Django deploy check against the dev settings and failed on HTTPS and
  `DEBUG` warnings. It now runs against `pykaraoke.settings.prod`.

[Unreleased]: https://github.com/alopesmendes/pykaraoke/commits/master
