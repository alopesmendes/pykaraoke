# API

*Every URL, what it accepts, what it returns, and who is allowed to reach it.*

This is a JSON API built with Django REST Framework. Routes are reversed by name, never hardcoded.
Status: **auth, account verification, events, participation and the playlist implemented** (Milestones 2 and 3). The HTML
overview is planned for Milestone 3 and is not described here.

## Operational endpoints

| Name           | Pattern        | Methods | View           | Response               | Access                     |
|----------------|----------------|---------|----------------|------------------------|----------------------------|
| `health`       | `/health/`     | GET     | `health`       | 200 `{"status": "ok"}` | public                     |
| `schema`       | `/api/schema/` | GET     | `SpectacularAPIView` | OpenAPI 3 document | `ENABLE_API_DOCS` on only  |
| `swagger-ui`   | `/api/docs/`   | GET     | `SpectacularSwaggerView` | Swagger UI page | `ENABLE_API_DOCS` on only  |

- `health` touches no database and no session, so it answers even when the DB is down.
- `health` allows plain HTTP (`SECURE_REDIRECT_EXEMPT` in `prod.py`), because Render's probe does
  not send HTTPS.
- The two docs routes answer 404 while `ENABLE_API_DOCS` is off. It is on in dev by default and
  off in prod, so prod does not list its endpoints.
- Any other method returns 405.

## Auth endpoints

JSON, no session, no CSRF. Both answer with `Cache-Control: no-store`.

| Name           | Pattern          | Methods | View          | Request body                          | Success                         | Errors                              |
|----------------|------------------|---------|---------------|---------------------------------------|---------------------------------|-------------------------------------|
| `auth-sign-up` | `/sign-up/`      | POST    | `SignUpView`  | `fullname`, `pseudo`, `password`      | 201 `participant_id`, `pseudo`, `access_token`, `refresh_token` | 400 invalid input, 409 pseudo taken |
| `auth-sign-in` | `/sign-in/`      | POST    | `SignInView`  | `pseudo`, `password`                  | 200 `access_token`, `refresh_token` | 400 missing field, 401 bad credentials |
| `auth-password-reset` | `/password-reset/` | POST | `PasswordResetRequestView` | `pseudo`, `email`, `language` (`fr` or `ja`, default `fr`) | 202, whatever the answer behind it | 400 missing field |
| `auth-password-reset-confirm` | `/password-reset/confirm/` | POST | `PasswordResetConfirmView` | `token`, `password` | 204, the person is not signed in | 400 `invalid_token` or `invalid_password` |
| `auth-sign-in-guest` | `/sign-in/guest/` | POST | `GuestSignInView` | `pseudo` only | 200 `access_token`, `refresh_token` | 400 missing field, 401 `code: guest_not_found` (unknown pseudo, or a banned guest: the same answer) |

- `pseudo` is unique whatever its case, so `Marie` and `marie` are one login.
- `password` is 8 to 24 characters and must contain an uppercase letter, a lowercase letter, a
  digit and a special character (anything that is not a letter or a digit, spaces included). Spaces
  are kept, and it is case-sensitive.
- A wrong password and an unknown pseudo both return 401 with the same body.
- Guest sign-in (#75) looks among guests only, and takes no password. A guest's account has no usable
  password, so the password sign-in refuses it. A user's pseudo does not sign a guest in.
- A guest reads only the events they are linked to: the list `GET /api/events/`, the event detail and their
  own participation (`GET`). On the playlist and in duets a guest sings as any singer does: they read, add,
  change or remove their own songs, ask for duets, and answer requests on their songs. Sign-up and changes
  to their place answer 404, as for an event they are not in. Their place stays with the sheet.

### Refresh and the signed-in participant

| Name                  | Pattern               | Methods | View                    | Body / headers                     | Success                                   | Errors                                              |
|-----------------------|-----------------------|---------|-------------------------|------------------------------------|-------------------------------------------|-----------------------------------------------------|
| `karaoke-token-refresh` | `/api/token/refresh/` | POST    | `CurrentTokenRefreshView` (SimpleJWT) | `refresh`                   | 200 `access`, `refresh`                   | 401 unknown, expired, already used or revoked token, or a token from before a role change |
| `karaoke-me`          | `/api/me/`            | GET     | `MeView`                | `Authorization: Bearer <access_token>` | 200 `pseudo`, `fullname`, `is_staff`, `is_verified` | 401 no token, bad or expired token                  |
| `karaoke-me-participations` | `/api/me/participations/` | GET | `MeParticipationsView` | `Authorization: Bearer <access_token>` | 200 list of own sign-ups: `id` (the event id), `title`, `place`, `starts_at`, `placement`, `intent` | 401 no token, bad or expired token |

- The refresh token rotates. Each response carries a new one and the old one is blacklisted, so a
  refresh token works once. A banned person's refresh tokens are revoked, so they cannot renew.
- The access token lasts 10 minutes. Renewing it is a call to the refresh route, not a new sign-in.
- `/api/me/` reads the name, the staff flag and the verification state from the database and the signed-in
  user. The frontend uses it to show the name, to decide whether the admin links appear, and to send an
  unverified account to `verify.html`. It is never a permission
  check: admin routes still refuse non-staff (401 when signed in, 404 when not).
- `/api/me/participations/` lists every event the caller signed up to, closed ones included, so the
  history page can show them. A closed event still answers 404 on its own route.
- The sign-up response never repeats the fullname or the password.

## Who can call what

Every event and participation route takes `Authorization: Bearer <access_token>`, the token from
sign-up or sign-in.

| Caller      | How they are identified                                      | Without it          |
|-------------|--------------------------------------------------------------|---------------------|
| Visitor     | no token, or a bad or expired token                          | 401 on participant routes, 404 on admin routes |
| Participant | a valid token. The token's user is the participant, and is not globally banned | 401 on admin routes |
| Verified participant | a participant whose account is verified (see [Account verification](#account-verification)) | 403 `account_unverified` on every participant route below |
| Admin       | a valid token whose `role` claim is `admin`, and that is still current (see below) | access granted      |

- A browser on another origin (the frontend) can call the API only from the origins listed in
  `CORS_ALLOWED_ORIGINS`. It is empty in production, so no other origin gets a CORS header. Dev
  allows `http://localhost:5500`, where `python -m http.server 5500 -d frontend` serves the pages.
- The admin role is **never** given through the API. It is set on the server with
  `python manage.py make_admin <pseudo>`.
- Admin routes answer **404 to anonymous visitors** and to holders of an expired or invalid token,
  so they do not show that the routes exist. A signed-in participant already knows them, so gets **401**.
- Every token carries a `role` claim (`admin`, `participant` or `guest`) and a `token_version`. Both
  are checked against the database on every request. A role change (`make_admin` or `demote_admin`) raises the
  version and blacklists the refresh tokens, so the tokens the account already holds get 401 on
  their next request, and the refresh route refuses them too. The account signs in again to get
  tokens with the new role. No grace period.

## Account verification

After sign-up an account is **not verified**. It can read `/api/me/`, refresh its token and use the three
routes below, and nothing else: every other participant route answers 403. A code is sent by email, or an
admin validates the account. All answers carry `Cache-Control: no-store`.

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant D as Database
  participant P as Brevo
  B->>A: POST verification (channel, contact, language)
  A->>D: check the limits, save the code hash, commit
  A->>P: send the code to the contact
  A-->>B: 202, the contact is forgotten
  B->>A: POST confirm (code)
  A->>D: count the try, compare the hash
  A-->>B: 204, or 400 invalid_code
```

| Name                           | Pattern                                      | Methods | Access        | Request body                    | Success                                                         | Errors |
|--------------------------------|----------------------------------------------|---------|---------------|---------------------------------|-----------------------------------------------------------------|--------|
| `karaoke-verification`         | `/api/me/verification/`                      | GET     | signed in     | none                            | 200 `channels`, `expires_at`, `resend_at`, `resends_left`       | 401    |
| `karaoke-verification`         | `/api/me/verification/`                      | POST    | signed in     | `channel`, `contact`, `language` (`fr` or `ja`, default `fr`) | 202 `expires_at`, `resend_at`, `resends_left` | 400 `invalid_contact` or `channel_unavailable`, 409 `already_verified`, 429 `too_many_codes` or `no_resend_left`, 503 `code_not_sent` |
| `karaoke-verification-confirm` | `/api/me/verification/confirm/`              | POST    | signed in     | `code`                          | 204                                                             | 400 `invalid_code`, 409 `already_verified` |
| `karaoke-admin-verification`   | `/api/admin/participants/<id>/verification/` | POST    | admin         | none                            | 204, also when the account is already verified                  | 404 unknown id; 401 for a participant |

- These routes use `IsSignedIn`, not `IsParticipant`, on purpose. `IsParticipant` extends it and also
  refuses an unverified account, so a **new participant route is closed by default**.
- The participant comes from the token, never from the body.
- `GET` lists `channels`, the ways to receive a code that are on. Today that is `["email"]`, and an empty
  list in production means email is not configured. `channel` accepts `email` and `sms`, and `sms` is
  refused with `channel_unavailable` until it is built (#58). `expires_at` and `resend_at` are `null` with no live code.
- `resends_left` counts re-sends after the first code. The first code is not a re-send, so a new account
  starts at 3 and the answer to the fourth code says 0.
- A refused `POST` still may have used a code. A failed send (`code_not_sent`) counts, because a timeout may
  have delivered the email.
- `confirm` answers `invalid_code` for a wrong, expired, missing or malformed code, with the same body, so the
  answer says nothing about which. A wrong try is counted even though the request is refused.
- The email address is used once and not stored. No answer, error or log holds it or the code.
- `429 too_many_codes` has a `Retry-After` header (whole seconds) when the cause is the 60 seconds between
  two codes. It has none when the cause is the site-wide daily limit.
- `make_admin` also validates the account, so the first admin of a fresh site is never stuck.

| Limit                      | Value                                                |
|----------------------------|------------------------------------------------------|
| Lifetime of a code         | 10 minutes, one use                                  |
| Wrong tries per code       | 5, then the code is dead                             |
| Wait between two codes     | 60 seconds                                           |
| Codes per account          | 4: the first and 3 re-sends, never reset. Then an admin validates |
| Emails for the whole site  | 100 in 24 hours                                      |

The unverified wall answers 403 with `{"detail": "...", "code": "account_unverified"}`. The frontend reads the
`code`, never the text. Every error body in this section carries a `code`.

## Password reset

A person who forgot their password asks with a pseudo and an email. Nothing is sent until an admin
accepts the request. The admin sees the typed email, the pseudo and the full name, and accepting sends a
one-time link to the typed address. All answers carry `Cache-Control: no-store`.

```mermaid
sequenceDiagram
  participant P as Person
  participant A as API
  participant D as Database
  participant M as Admin
  participant B as Brevo
  P->>A: POST /password-reset/
  A->>D: save one pending request, unless a limit applies
  A-->>P: 202, always
  M->>A: POST accept
  A->>B: send the link to the typed address
  A->>D: save the token hash, delete the request
  A-->>M: 204
  P->>A: POST /password-reset/confirm/ (token, password)
  A->>D: set the password, revoke sessions, delete the link
  A-->>P: 204, nobody is signed in
```

| Name | Pattern | Methods | Access | Request body | Success | Errors |
|------|---------|---------|--------|--------------|---------|--------|
| `karaoke-admin-password-resets` | `/api/admin/password-reset-requests/` | GET | admin | none | 200 list of `participant_id`, `pseudo`, `fullname`, `email`, `created_at`, oldest first | 401 participant, 404 anonymous |
| `karaoke-admin-password-reset-accept` | `/api/admin/password-reset-requests/<id>/accept/` | POST | admin | none | 204 | 404 no pending request, 503 `link_not_sent` or `reset_unavailable` (the request stays) |
| `karaoke-admin-password-reset-refuse` | `/api/admin/password-reset-requests/<id>/refuse/` | POST | admin | none | 204, the request is deleted and nothing is sent | 404 no pending request |

| Rule | Value |
|------|-------|
| Wait between two requests on one account | 60 seconds. A request inside it is dropped silently |
| Requests on one account | 5 per 24-hour window, which opens at the first request. Later ones are dropped silently |
| Pending requests on one account | 1. A new request replaces it |
| Lifetime of a link | 30 minutes, one use |
| New password | the sign-up rules: 8 to 24 characters, an uppercase letter, a lowercase letter, a digit and a special character |

- The 202 is the same for an unknown pseudo, a banned account, a limit and a valid request. No answer
  shows which accounts exist.
- A malformed address gets the same 202 and nothing is saved. A missing field gets 400 with the
  serializer's field errors.
- Accept sends the link before it saves the token. A failed send leaves no live link and keeps the request,
  so the admin can try again.
- Confirm answers 400 `invalid_token` for an unknown, used or expired link, all with the same body. A
  password that breaks the rules answers 400 `invalid_password` and keeps the link live.
- A successful confirm revokes every session of the account and deletes its links. The person goes to
  sign-in: the answer carries no tokens.

## Events and participation

### Placement lifecycle

Each participation has an `intent` (set by the participant) and a `placement` (set by the system,
overridable by the admin). The lifecycle of `placement`:

```mermaid
stateDiagram-v2
  [*] --> waiting: sign-up before the deadline
  [*] --> accepted: sign-up after the deadline, seats left
  [*] --> waiting: sign-up after the deadline, no seats left
  waiting --> accepted: deadline run, or a seat frees up
  accepted --> refused: admin override
  waiting --> refused: admin override
```

Rules behind the diagram:

| Rule                                 | Behaviour                                                                                 |
|--------------------------------------|-------------------------------------------------------------------------------------------|
| Headcount                            | Each accepted, going participant takes 1 + `invites` seats. Invites have no account       |
| Priority at the deadline             | Tier A is placed before tier B, first come within a tier. See the tier table below        |
| Priority tiers                       | Tier A: first time, or last signed-up event ended `waiting` or `refused`. Tier B: last signed-up event ended `accepted` |
| Too big to fit                       | Skipped; smaller groups behind them can still get a place                                 |
| Not going                            | Frees the seats. The next waiting going participant is promoted, after the deadline only  |
| Invite change over capacity          | Refused with 409, the old count is kept                                                   |
| Admin override                       | Can set any placement, including past capacity. Does not promote anyone                   |
| Closed event                         | Over from its start time. Hidden from participants, still listed for admins with `is_closed` |
| Default deadline                     | The day before the event starts, when the admin does not send `signup_deadline`          |
| Global ban                           | Sign-in answers 401 with the wrong-password body. Refresh tokens are revoked. Every participant request is refused with 401, so an access token issued before the ban stops working. Seats in upcoming events are refused, and the next waiting person is promoted after the deadline |
| Per-event ban                        | Sign-up to that event answers 403. The seat in that event is refused. Other events are unaffected. A guest cannot be banned: the ban answers 409, since a guest is cancelled on the sheet |
| Unban                                | Lifts one ban (global or one event). Sign-in and sign-up work again. Refused placements are not restored |
| Delete event                         | Admin only, before the event starts. Removes the event, its participations and its bans. After the start, 409 |

The deadline run is `python manage.py place_due_events`. It runs placement for every open event
whose deadline has passed, then deletes the guests whose latest event is over (#75). Schedule it with
the platform's cron (not yet set up).

### Admin routes

| Name                     | Pattern                                                    | Methods | View                 | Body                                                                            | Success                                                  | Errors                                   |
|--------------------------|------------------------------------------------------------|---------|----------------------|---------------------------------------------------------------------------------|----------------------------------------------------------|------------------------------------------|
| `karaoke-admin-events`   | `/api/admin/events/`                                       | GET     | `AdminEventsView`    | none                                                                            | 200 list of every event, each with `is_closed` and `seats_taken` (accepted, going seats including invites)           | 401 non-admin, and 404 for a bad or expired token |
| `karaoke-admin-events`   | `/api/admin/events/`                                       | POST    | `AdminEventsView`    | all optional: `title`, `place`, `starts_at`, `capacity`, `duration_minutes`, `signup_deadline` (defaults below) | 201 the event (no `is_closed`)                           | 400 invalid, 401 non-admin               |
| `karaoke-admin-roster`   | `/api/admin/events/<event_id>/participations/`             | GET     | `AdminRosterView`    | none                                                                            | 200 `capacity`, `seats_taken`, `rows`                    | 404 unknown event, 401 non-admin             |
| `karaoke-admin-placement`| `/api/admin/events/<event_id>/participations/<participant_id>/` | PATCH | `AdminPlacementView` | `placement`: `accepted`, `waiting` or `refused`                                 | 200 the participation                                    | 400 unknown value, 404 unknown, 401 non-admin |
| `karaoke-admin-event`    | `/api/admin/events/<event_id>/`                            | DELETE  | `AdminEventView`     | none                                                                            | 204, the event and its participations and bans are removed | 404 unknown, 401 non-admin, 409 already started |
| `karaoke-admin-event`    | `/api/admin/events/<event_id>/`                            | PATCH   | `AdminEventView`     | `capacity`: integer 1 to 20, required | 200 the event. A raise gives the new seats to the waiting list once the sign-up deadline has passed | 400 out of range, 404 unknown, 401 non-admin, 409 below the seats taken or the event has started (`code: event_started`); nothing changes |
| `karaoke-admin-bans`     | `/api/admin/participants/<participant_id>/bans/`           | POST    | `AdminBanView`       | optional `event_id`. Empty means a global ban                                   | 201 `participant_id`, `event_id` (null when global)      | 401 non-admin, 409 already banned            |
| `karaoke-admin-bans`     | `/api/admin/participants/<participant_id>/bans/`           | DELETE  | `AdminBanView`       | optional `event_id` as a query parameter. Empty lifts the global ban            | 204                                                      | 404 no such ban, 401 non-admin                  |
| `karaoke-admin-history`  | `/api/admin/participants/<participant_id>/history/`        | GET     | `AdminHistoryView`   | none                                                                            | 200 list of the participant's events                     | 401 non-admin                            |
| `karaoke-admin-users`    | `/api/admin/participants/`                                 | GET     | `AdminUsersView`     | query: `page`, `page_size`, `status`, `event_id`, `search`, `role`                    | 200 `{count, page, page_size, results}`                  | 400 bad `page`, `page_size`, `status` or `event_id`, 404 unknown `event_id`, 401 non-admin |
| `karaoke-admin-user`     | `/api/admin/participants/<participant_id>/`                | GET     | `AdminUserView`      | none                                                                            | 200 the user and their events                            | 404 unknown user, 401 non-admin              |
| `karaoke-admin-user`     | `/api/admin/participants/<participant_id>/`                | DELETE  | `AdminUserView`      | none                                                                            | 204, the user is deleted for good                        | 404 unknown user, 401 non-admin, 409 own account or an admin |
| `karaoke-admin-dashboard`| `/api/admin/dashboard/`                                    | GET     | `AdminDashboardView` | none                                                                            | 200 the counts (see below)                               | 401 non-admin; 404 anonymous or bad token    |
| `karaoke-admin-guests-import` | `/api/admin/guests/import/`                           | POST    | `GuestImportView`    | multipart: `event_date` (`YYYY-MM-DD`) and `file` (a `.csv` export of the sheet, at most 1 MB) | 200 `created`, `updated`, `skipped`, `errors` (a `line` and a `code` per bad row) | 400 `invalid_csv` or a bad file or date, 401 non-admin, 404 anonymous, bad token or bad sync token |

- The sheet import (#75) reads the columns `Pseudo`, `Nom & Prénom`, `Statut`, `Invités` and
  `ID Réponse` from the CSV export, which may have a title, a summary and one table per section
  (confirmed, waiting, cancelled), each with its own header. A header may carry a note in brackets
  (`ID Réponse (ne pas modifier)`). Placeholder rows are skipped, and the other columns are ignored. The status labels are `Confirmé`, `En attente`
  and `Annulé`. An event starting on `event_date` is created when none exists, at the default hour. A
  row with an unknown status, a guest count outside 0 to 3, a blank pseudo or name, or a missing
  response id is reported in `errors` and the others still go in. A guest is matched by pseudo among
  guests, and a participation by `ID Réponse`, so a re-import changes nothing twice. A response id is
  at most 128 characters.
- The same route also takes JSON (`Content-Type: application/json`): `event_date` and a `rows` list of
  `pseudo`, `fullname`, `status`, `invites` and `response_id`, all text. The sheet's script posts this
  form. Each row is checked the same way as a CSV row, and `line` in `errors` is its position from 1.
- The sheet's script pushes the same JSON body with the header `X-Sync-Token: <KARAOKE_SYNC_TOKEN>`
  instead of an admin JWT (#87). The token opens this route only: every other admin route still
  answers 404 to it. A wrong token, or no `KARAOKE_SYNC_TOKEN` configured, answers 404, so the route
  does not show that it exists. The script pushes one date per call, and never a date already past.
- The JSON body also takes `replace` (boolean, default `false`) (#89). With `true`, the guests of that
  evening whose `response_id` is not in `rows` are removed: their participation goes, and a guest
  left with no evening goes with their full name. Only guest participations are removed, so a site
  sign-up keeps its place, and the evening keeps its capacity. With `rows` empty, every sheet guest of
  the evening is removed. Without `replace`, a row missing from a push is still ignored.
- A `Confirmé` row takes a seat when one is left. If the event has no seat for the row (its guests included), it goes
  to the waiting list, as `En attente` does. A re-import keeps a seat the guest already holds. An `En attente` row
  is placed by the deadline, as for any sign-up.
- The roster rows carry each participant's `pseudo`, `fullname`, `role`, `intent`, `placement`, `invites`
  and `signed_up_at`. It is the only place a participant's full name leaves the server, and it is
  sent with `Cache-Control: no-store`.
- `seats_taken` counts accepted, going participants and their invites, against `capacity`.

### Admin users

Both routes answer with `Cache-Control: no-store`. The list is newest account first. Each result has
`id`, `pseudo`, `fullname`, `created_at`, `karaoke_count`, `is_globally_banned`, `is_verified` and `event_status`.
`event_status` is where that user stands in the event in `event_id`: `going`, `waiting`, `not_going`,
`refused`, `banned` (a ban on that event or a global one wins over the sign-up) or `not_signed_up`. It is
`null` when no `event_id` is given.
`karaoke_count` is the number of participations (all events, past and future) with intent going and
placement accepted, whatever the filter.

`status` is read for the event in `event_id`:

| `status`            | Matches                                                  | Needs `event_id` |
|---------------------|----------------------------------------------------------|------------------|
| `going`             | intent going and placement accepted                      | yes              |
| `waiting`           | intent going and placement waiting                       | yes              |
| `not_going`         | intent not_going                                         | yes              |
| `banned_from_event` | a ban on that event, or a global ban                     | yes              |
| `globally_banned`   | a global ban                                             | no               |
| `unverified`        | an account that is not verified yet                      | no               |

- A status that needs an event, with no `event_id`, answers 200 with an empty page (`count` 0), not an
  error. An unknown `event_id` with such a status answers 404.
- A given `event_id` is always checked (404 if unknown), with any `status` or none. It narrows the list only
  for a status that needs an event; for the others it only fills `event_status`.
- `search` is trimmed and matches `pseudo` or `fullname`, case-insensitive, "contains".
- A page past the last is empty, and `count` still gives the total. The query count is fixed,
  whatever the page size.

The detail (`karaoke-admin-user` GET) returns `id`, `pseudo`, `fullname`, `created_at`, `is_staff`,
`is_globally_banned`, `is_verified` and `events`, latest start first. Each event has `event_id`, `title`, `place`,
`starts_at`, `intent`, `placement`, `invites` and `is_banned`.

- `events` holds every event the user signed up to plus every event with a ban on them. For a ban
  without a sign-up, `intent` and `placement` are null and `invites` is 0.
- `is_banned` is an event ban only. A global ban shows in `is_globally_banned`.

Deleting (`karaoke-admin-user` DELETE):

- The caller and any admin account cannot be deleted (409), so the admins cannot lock themselves out.
- Refresh tokens are revoked first and the sign-in account is removed: the old access token gets 401
  and the pseudo can be taken again.
- Participations, bans, songs (with the duet requests on them) and the duet requests the user made
  go in one transaction. Seats freed this way promote nobody from the waiting list, like the
  placement override. See [DATABASE.md](DATABASE.md).

### Admin dashboard

`GET /api/admin/dashboard/` takes no parameter and answers with `Cache-Control: no-store`. It is a
plain query, not a database view: no migration.

| Field                   | Counts                                                              |
|-------------------------|---------------------------------------------------------------------|
| `users`                 | every account                                                       |
| `globally_banned_users` | users with a global ban                                             |
| `open_events`           | events not yet started                                              |
| `closed_events`         | events started (the same `is_closed` rule as everywhere)            |
| `signups`               | `{going, waiting, not_going, refused}`, see below                   |
| `event_bans`            | bans on one event. A global ban is counted in `globally_banned_users` only |

Every sign-up in every event is counted in exactly one status:

| Status      | When                                                    |
|-------------|---------------------------------------------------------|
| `not_going` | intent not going, whatever the placement                |
| `going`     | otherwise, placement accepted                           |
| `waiting`   | otherwise, placement waiting                            |
| `refused`   | otherwise, placement refused (an admin override of a going sign-up counts here) |

- Banning a user from an event sets their sign-up to not going and refused, so it counts in
  `not_going`, not in `refused`. A ban moves a person from `waiting` to `not_going`.
- The use case makes five queries (events, users, banned users, sign-ups, bans) whatever the amount
  of data, and counts with the domain rule `signup_status`. `BanRepository.list_all` is new.
- The detail page also uses `karaoke-admin-placement` and `karaoke-admin-bans`, unchanged.

### Participant routes

| Name                  | Pattern                                | Methods     | View                     | Body                          | Success                                         | Errors                                              |
|-----------------------|----------------------------------------|-------------|--------------------------|-------------------------------|-------------------------------------------------|-----------------------------------------------------|
| `karaoke-events`      | `/api/events/`                         | GET         | `ParticipantEventsView`  | none                          | 200 list of open events, each with `seats_taken` (a guest: only the events they are linked to) | 401 no token                                        |
| `karaoke-event`       | `/api/events/<event_id>/`              | GET         | `ParticipantEventView`   | none                          | 200 the event, with `seats_taken` | 401, 404 unknown, closed, or a guest not linked to it |
| `karaoke-participation` | `/api/events/<event_id>/participation/` | POST     | `OwnParticipationView`   | optional `invites` (default 0) | 201 the participation                           | 400 invites below 0 or above 3, 401, 404 unknown or closed, 409 already signed up or invites over capacity |
| `karaoke-participation` | `/api/events/<event_id>/participation/` | GET      | `OwnParticipationView`   | none                          | 200 own participation, with `place` and `starts_at` of the event | 401, 404 unknown, closed, or not signed up (a guest: only their own event) |
| `karaoke-participation` | `/api/events/<event_id>/participation/` | PATCH    | `OwnParticipationView`   | optional `intent`, `invites`  | 200 the participation                           | 400 invites below 0 or above 3, or unknown intent, 401, 404, 409 over capacity |

- An event's `id`, `title`, `place`, `starts_at`, `capacity`, `duration_minutes` and `signup_deadline` are returned.
  The admin list adds `is_closed`.
- Sign-up returns the placement straight away: `waiting` before the deadline, and `accepted` or
  `waiting` after it depending on the seats left.

### Forms

| Field             | Route                                  | Type                   | Constraints                                       | Default                        |
|-------------------|----------------------------------------|------------------------|---------------------------------------------------|--------------------------------|
| `title`           | `karaoke-admin-events` POST            | `CharField`            | ≤ 120 chars                                       | `Karaoke`                      |
| `place`           | `karaoke-admin-events` POST            | `CharField`            | ≤ 120 chars                                       | `https://maps.app.goo.gl/fWY4x1zcAJsrZrFH6` |
| `starts_at`       | `karaoke-admin-events` POST            | `DateTimeField`        | ISO 8601                                          | the coming Saturday at 18h00, Europe/Paris. On a Saturday at or after 18h00, the next one |
| `capacity`        | `karaoke-admin-events` POST            | `IntegerField`         | 1 to 20 (checked in the domain)                   | 12                             |
| `duration_minutes`| `karaoke-admin-events` POST            | `IntegerField`         | 1 to 360 (6 hours)                                | 180                            |
| `signup_deadline` | `karaoke-admin-events` POST            | `DateTimeField`        | must not be after `starts_at`                     | `starts_at` − 1 day            |
| `url`             | `karaoke-playlist` POST                | `CharField`            | ≤ 500 chars; a YouTube link                      | required                       |
| `duration_seconds`| `karaoke-playlist` POST and PATCH      | `IntegerField`         | 10 to 1200 (checked in the domain), used only when the lookup fails | none. Required when the lookup fails |
| `title`           | `karaoke-playlist` POST and PATCH      | `CharField`            | ≤ 200 chars                                       | the lookup's title, else the id |
| `page`            | `karaoke-playlist` GET, `karaoke-admin-users` GET | `IntegerField` | 1 to 100000                                     | 1                              |
| `page_size`       | `karaoke-playlist` GET, `karaoke-admin-users` GET | `IntegerField` | 1 to 50                                         | 20                             |
| `status`          | `karaoke-admin-users` GET              | `ChoiceField`          | `going`, `not_going`, `waiting`, `banned_from_event`, `globally_banned` | none (optional)  |
| `event_id`        | `karaoke-admin-users` GET              | `UUIDField`            | a UUID                                            | none (optional)                |
| `search`          | `karaoke-admin-users` GET              | `CharField`            | ≤ 120 chars, trimmed                              | none (optional)                |
| `role`            | `karaoke-admin-users` GET              | `ChoiceField`          | `participant`, `admin`, `guest`                   | none (optional: everyone)      |
| `status`          | `karaoke-duet-request` PATCH           | `ChoiceField`          | `accepted`, `declined`                            | required                       |
| `invites`         | `karaoke-participation` POST and PATCH | `IntegerField`         | 0 to 3 (checked in the domain)                    | 0 on POST, unchanged on PATCH  |
| `intent`          | `karaoke-participation` PATCH          | `ChoiceField`          | `going`, `not_going`                              | unchanged                      |
| `placement`       | `karaoke-admin-placement` PATCH        | `ChoiceField`          | `accepted`, `waiting`, `refused`                  | required                       |

Creating an event accepts an empty body: every field left out takes its default, and a field that is
sent replaces it and is validated as usual. `signup_deadline` has no default of its own: left out, it
is the day before `starts_at`. The defaults are applied in the use case, not the serializer.

A participant brings at most 3 invites, set at sign-up and on change. Participations stored with more
keep them until the participant changes the count. A password is 8 to 24 characters at sign-up only;
sign-in does not check its length, so older longer passwords still work.

### Errors

| Refusal                                      | Status | `detail`                                          |
|----------------------------------------------|--------|---------------------------------------------------|
| Event or participation not found, event closed | 404  | Not found                                         |
| Already signed up to this event              | 409    | You already signed up to this event               |
| Invite count does not fit the capacity       | 409    | Not enough places left for these invites          |
| Negative invites, or more than 3             | 400    | Invites must be between 0 and 3                   |
| Invalid event details                        | 400    | Invalid event details                             |
| Event has already started (delete)           | 409    | The event has already started                     |
| Banned from this event (sign-up)             | 403    | You cannot sign up to this event                  |
| Participant already banned in this scope     | 409    | This participant is already banned                |
| No such ban to lift                          | 404    | Not found                                         |
| Database unreachable (any route)             | 503    | The service is unavailable. Try again in a moment (`code: service_unavailable`, `Retry-After: 30`) |
| Any other invalid input                      | 400    | Invalid request, or the serializer's field errors |
| Not a YouTube link                           | 400    | Use a YouTube link                                |
| Length outside 10 s to 20 min                | 400    | The length must be between 10 seconds and 20 minutes |
| Lookup failed and no length given            | 400    | `detail` plus `"code": "duration_required"`       |
| Song already in the playlist                 | 409    | `detail` plus `"song_id"` of the existing song    |
| Singer at or over their time share          | 409    | Your time share is used up                        |
| Not an accepted, going participant (adding)  | 403    | Only accepted, going participants can add songs or ask for duets |
| Not the owner of the song                    | 403    | Only the singer who added this song can change it |
| Not going (reading the playlist or budget)   | 404    | Not found                                         |
| Song or duet request not in this event       | 404    | Not found                                         |
| Asking for a duet on your own song           | 409    | You already sing this song                        |
| Asking twice for the same duet               | 409    | You already asked to sing this song together      |
| Duet answer not accepted or declined         | 400    | A duet is accepted or declined                    |
| Duet inbox, caller has no song in the event  | 403    | Only the singer who added this song can change it |
| Signed-in participant no longer exists       | 401    | Sign in again                                     |
| Unverified account on a participant route    | 403    | `detail` plus `"code": "account_unverified"`      |
| Verification: bad email address              | 400    | `detail` plus `"code": "invalid_contact"`          |
| Verification: wrong, expired or malformed code | 400  | `detail` plus `"code": "invalid_code"`             |
| Verification: way not available              | 400    | `detail` plus `"code": "channel_unavailable"`      |
| Verification: account already verified       | 409    | `detail` plus `"code": "already_verified"`         |
| Verification: asked too soon, or site limit  | 429    | `detail` plus `"code": "too_many_codes"`           |
| Verification: no re-send left                | 429    | `detail` plus `"code": "no_resend_left"`           |
| Verification: the code could not be sent     | 503    | `detail` plus `"code": "code_not_sent"`            |
| Reset confirm: link unknown, used or expired | 400    | `detail` plus `"code": "invalid_token"`             |
| Reset confirm: password breaks the rules     | 400    | `detail` plus `"code": "invalid_password"`          |
| Reset accept or refuse: no pending request   | 404    | Not found                                         |
| Reset accept: the link could not be sent     | 503    | `detail` plus `"code": "link_not_sent"`, request kept |
| Reset accept: reset emails are off           | 503    | `detail` plus `"code": "reset_unavailable"`, request kept |
| User not found (admin users)                 | 404    | Not found. `UserNotFound`                         |
| Deleting your own account                    | 409    | You cannot delete your own account. `CannotDeleteSelf` |
| Deleting an admin account                    | 409    | An admin account cannot be deleted. `CannotDeleteStaff` |

The `detail` strings are English source text, translated through `gettext_lazy`.

### Playlist

Only going participants read the playlist and the budget, and only accepted, going participants add
songs or ask for duets. A closed event answers 404 to everyone.

| Name                     | Pattern                                                      | Methods | View                 | Body / query                                  | Success                                                                 |
|--------------------------|--------------------------------------------------------------|---------|----------------------|-----------------------------------------------|-------------------------------------------------------------------------|
| `karaoke-playlist`       | `/api/events/<event_id>/playlist/`                           | GET     | `PlaylistView`       | `page`, `page_size`                           | 200 `{count, page, page_size, results}`. Each song: `id`, `url`, `provider`, `title`, `duration_seconds`, `owner_pseudo`, `is_mine`, `added_at`, `co_singers` |
| `karaoke-playlist`       | `/api/events/<event_id>/playlist/`                           | POST    | `PlaylistView`       | `url`, optional `duration_seconds`, `title`   | 201 the song (no owner fields)                                          |
| `karaoke-playlist-budget`| `/api/events/<event_id>/playlist/budget/`                    | GET     | `PlaylistBudgetView` | none                                          | 200 `event_seconds`, `singers`, `share_seconds`, `approx_songs`, `used_seconds`, `remaining_share_seconds`, `event_remaining_seconds` |
| `karaoke-playlist-song`  | `/api/events/<event_id>/playlist/<song_id>/`                 | PATCH   | `PlaylistSongView`   | optional `url`, `duration_seconds`, `title`   | 200 the song                                                            |
| `karaoke-playlist-song`  | `/api/events/<event_id>/playlist/<song_id>/`                 | DELETE  | `PlaylistSongView`   | none                                          | 204                                                                     |
| `karaoke-duet-requests`  | `/api/events/<event_id>/playlist/<song_id>/duet-requests/`   | POST    | `DuetRequestsView`   | none                                          | 201 `id`, `song_id`, `status: pending`                                  |
| `karaoke-duet-request`   | `/api/events/<event_id>/playlist/duet-requests/<request_id>/`| PATCH   | `DuetRequestView`    | `status`: `accepted` or `declined`            | 200 `id`, `song_id`, `status`. Owner only (403 otherwise)               |
| `karaoke-duet-inbox`     | `/api/events/<event_id>/playlist/duet-requests/`             | GET     | `DuetInboxView`      | none                                          | 200 list of pending requests on the caller's songs: `id`, `song_id`, `song_title`, `requester_pseudo`, `status` (always `pending`) |

- The duet inbox is for singers with a song in this event. A caller with no song here gets 403, and a
  closed event 404. Requests the owner already answered are left out.
- `page_size` is capped at 50. A page past the last one is empty, and `count` still gives the total.
- The list has a fixed number of queries, whatever the page size.
- Song lengths come from the YouTube Data API when `YOUTUBE_API_KEY` is set. Without it, or when
  a lookup fails, the singer sends `duration_seconds` by hand. The server never fetches the link itself.
- The time share is `duration_minutes` × 60 ÷ singers. Before `signup_deadline` the singers are
  the event's `capacity`. After it they are the accepted, going participants, and the share moves
  with them. Invites have no account, so they do not sing.
- A duet adds no time to the co-singer, and a co-singer at their share can still ask.
- Stopping going, being refused or being banned removes that person's songs and duet requests in
  open events. Closed events keep their history.
- Deleting an event removes its songs and duet requests too.

### Not built yet

- Rate limiting on the write routes ([SECURITY.md](SECURITY.md) lists it as a Milestone 2 item).
- The HTML overview and the confirmation modal (Milestone 3).

## See also

- Where each rule is implemented: [ARCHITECTURE.md](ARCHITECTURE.md)
- Models and constraints behind these routes: [DATABASE.md](DATABASE.md)
- Token handling and personal data: [SECURITY.md](SECURITY.md)
