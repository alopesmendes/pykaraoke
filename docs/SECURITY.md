# Security

*What pykaraoke protects, how, and what it deliberately does not protect.*

## Threat model

A private site for one group of friends, holding real names and contact details. Realistic risks,
in order:

1. A password or a token leaks (shared, phished, read from a screen) and a stranger signs up,
   cancels seats or edits someone's playlist.
2. Personal data lingers for years after a night nobody remembers.
3. A secret ends up committed to a public GitHub repository.
4. Someone floods sign-up and sign-in: junk accounts, or password guessing. No rate limit exists
   yet (see Abuse). The verification step slows junk accounts down but does not stop a stranger who
   has the link: a code proves someone owns an inbox, not that they are a friend.
5. A stranger asks for a reset on a friend's account. The request only reaches the admin, who refuses
   it, and the answer to the asker is the same whether or not the account exists.

Explicitly **not** in the threat model: a targeted attacker, insider threat, DDoS.

## Access control

There are no event links. A participant signs up with a pseudo and a password, and the JSON API
answers to a JWT bearer token. The password is stored only as a salted hash (Django's hasher).

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant U as use case
  B->>A: POST /sign-in/ with pseudo and password
  A->>U: SignInUseCase
  U-->>A: access and refresh token, or invalid credentials
  A-->>B: 200 with no-store, or 401
  B->>A: request with Authorization Bearer
  A->>A: verify token, refuse a global ban
  A->>U: use case, participant id taken from the token
  U-->>A: result, or a refusal
  A-->>B: 200, or 404 for what the caller may not see
```

Rules:

- **Identity comes from the token**, never from the body or the URL (`participant_id_of`).
- Sign-in answers a wrong pseudo, a wrong password and a global ban with the same body, and
  hashes the password in every case, so it cannot be used to probe pseudos or measure time.
- An unknown or closed event, and an event the caller is not going to, answer **404, not 403**.
  A 403 confirms the event exists.
- **An unverified account can do nothing but verify.** `IsParticipant`, the class every participant route
  uses, also refuses an account with no `verified_at` (403, `code: account_unverified`). Only `/api/me/`
  and the verification routes use `IsSignedIn`, which skips that check, so a new route is closed by
  default. See [API.md](API.md#account-verification).
- Admin routes need a token whose `role` claim is `admin` and whose `token_version` is current. An
  anonymous visitor, a bad signature or an expired token gets **404**. A signed-in participant, or a
  token from before a role change, gets **401** (`AdminJWTAuthentication`, `IsAdminOr404`).
- The admin role is set and taken away on the server with `make_admin` and `demote_admin`, never through
  the API or the Django admin,
  where the staff flag is read-only (`adapters/outbound/db/karaoke/admin.py`). A role change
  invalidates the tokens the account holds, access and refresh, so a token cannot keep an old role.
- Every view names its authentication and permission classes. DRF has no default permission class,
  so a view that names none is public. Review for it.
- A ban is checked on every participant request, not only at sign-in. An access token lasts 10
  minutes and cannot be revoked, so the ban is the only thing that stops it. A global ban answers
  401 at sign-in with the wrong-password body, and revokes the refresh tokens.

### Tokens in the browser and cross-origin calls

The frontend (`frontend/`, built in issue #43) keeps the access and refresh tokens in
`localStorage`. That is a known trade-off, and the choice to accept it:

- `localStorage` is readable by **any script running on the page**. A script injected through a
  future XSS bug could read both tokens. The frontend therefore never puts API or user data into
  `innerHTML`, and every user string goes in with `textContent`.
- The refresh token lasts 7 days and rotates on every use. Once either copy of a stolen token is
  used, the other stops working, so the theft shows at the victim's next refresh.
- The access token lasts 10 minutes. The frontend renews it silently with the refresh token and
  signs the user out when the refresh is refused. One tab renews at a time (in browsers with Web Locks), and a link
  clicked meanwhile waits for the new pair. Leaving the page another way during a renewal (reload, back, close) can still
  lose it, and then the person signs in again.
- Moving the tokens to `HttpOnly` cookies is the stronger option. It needs CSRF protection on
  every state-changing route and a same-site setup, so it is not done here. Revisit with the first
  public deployment.

### Saved data in the browser

Participant pages keep their last answers in `localStorage`, to show them while the server wakes up (#92).
The API sends `no-store`, so the browser's own cache keeps nothing. This copy is made on purpose, in
`js/data-cache.js`, under these limits:

| Kept | Never kept |
|---|---|
| own profile (pseudo, role, verified), open events with their place, own sign-ups, playlist with the singers' pseudos, time budget | any full name, any admin route, verification, duet requests, anything typed in a form (but see [unsent changes](#unsent-changes-in-the-browser)) |

| Erased | What goes |
|---|---|
| Sign-out, a session that ended, a new sign-in | everything |
| 7 days after it was saved | that entry, at the next visit to any page. With no visit, it stays, unused |
| A live 403 or 404 | that entry and what is under it |

- **Accepted risk:** on a shared computer, someone who does not sign out leaves event places and pseudos
  readable. The tokens above are there too, and while they work they give access to the same data and more.
- A banned or deleted account keeps its copy until the API next answers it with a 401. While the server sleeps, or
  with no connection, the copy still shows.
- Deleting a user does not reach other people's browsers: their pseudo can stay in a saved playlist until that
  page is next updated.
- Each sign-in gets a random id (`pykaraoke.session`). After a sign-out, or once another account signed in, a
  late answer is not saved, a renewed token pair is dropped, and a waiting change is not sent.
- The list of paths is an allow-list. Adding one means checking its answer for personal data first.

### Unsent changes in the browser

Changes a participant makes wait in `localStorage` (`pykaraoke.outbox`) until the server answers (#93): the event id and
title, the intent and guests, song links and titles, duet answers, and the participant id of the person who made
them. Only the seven kinds listed in `js/outbox.js` can be queued: never a password, a code, a token or an admin action.

| Case | Unsent changes |
|---|---|
| Signing out | the person confirms, then theirs are erased, and the refused ones with them |
| The session ended by itself | kept, and sent when the same person signs in again |
| Another account signs in | kept, never shown to it nor sent by it. A page still open for the first account sends nothing more, and reloads at its next change |
| Refused by the server | kept with its reason until dismissed, signed out, or 7 days old |
| 7 days after they were made | erased, at the next visit to any page. With no visit, they stay, unused |

- **The owner is the participant id** in the access token (`sub`), not the pseudo, so a new account with a reused
  pseudo gets nothing.
- **Accepted risk:** on a shared computer, the changes of a session that ended by itself stay readable in the
  browser's storage until they are sent or erased.
- A change can be up to 7 days old when it is sent, and it then wins over a newer choice made on another device.
- Deleting a user does not reach the changes saved in their browser. Nobody can sign in with that id again, so they are never
  sent, and go with the 7-day rule.
- The queue gives no rights. Each change is a normal API call with the person's token, and the server checks it when
  it arrives.

Cross-origin calls are allowed only from `CORS_ALLOWED_ORIGINS` (see [API.md](API.md)). Production
sets none, so no other origin can read a response. Dev allows `http://localhost:5500` only.
CORS is not an access control: it only decides whether a browser shows a response to another
origin. Every route still checks the token.

## Django settings baseline

Production must satisfy `python manage.py check --deploy` with no warnings. The ANALYSIS/SECURITY
job in `ci.yml` runs it on every push. Both deploy workflows wait for it.

| Setting                                       | Production value                                    |
|-----------------------------------------------|-----------------------------------------------------|
| `DEBUG`                                       | `False`                                             |
| `SECRET_KEY`                                  | from the environment, never committed               |
| `JWT_SIGNING_KEY`                             | from the environment, never committed. At least 32 bytes in production (RFC 7518 section 3.2): prod settings refuse to load with a shorter one |
| `ALLOWED_HOSTS`                               | the real hostnames, never `["*"]`                   |
| `SECURE_SSL_REDIRECT`                         | `True`                                              |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | `True`                                              |
| `SESSION_COOKIE_HTTPONLY`                     | `True`                                              |
| `SECURE_HSTS_SECONDS`                         | `31536000`, with `INCLUDE_SUBDOMAINS` and `PRELOAD` |
| `X_FRAME_OPTIONS`                             | `DENY`                                              |
| `SECURE_CONTENT_TYPE_NOSNIFF`                 | `True`                                              |
| `CSRF_TRUSTED_ORIGINS`                        | the real origins                                    |

CSRF protection stays on for the Django admin. The API reads no cookie for authentication, only
the bearer header, so a forged cross-site request carries no credential. That changes the day the
tokens move to `HttpOnly` cookies: CSRF protection is then required on every write route.

## Deployment

| Control                                                                               | Why                                                                                                                                                                                            | What breaks if it changes                                                                                                                                        |
|---------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `ENABLE_API_DOCS` off in prod                                                         | `/api/schema/` and `/api/docs/` map every route; they answer 404 unless the flag is on                                                                                                         | Setting it in prod publishes the API surface                                                                                                                     |
| `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`                       | Render terminates TLS, so Django sees plain HTTP and would redirect forever                                                                                                                    | Behind anything but Render, a client can forge the header and fake HTTPS                                                                                         |
| `SECURE_REDIRECT_EXEMPT` for `/health/`                                               | The container health check speaks plain HTTP                                                                                                                                                   | Dropping it fails the check with a redirect                                                                                                                      |
| Deploy hooks are GitHub secrets (`RENDER_DEPLOY_HOOK_DEV`, `RENDER_DEPLOY_HOOK_PROD`) | A hook URL deploys with no other auth; anyone holding it can trigger a build. A workflow on any branch can read a repository secret, so the gate on who can edit workflows is what protects it | Committing one means rotating it in Render first                                                                                                                 |
| Reviewer on the `production` environment                                              | the deploy job in `deploy-prod.yml` waits for a human approval on a manual prod run, after CI has been checked, before tagging and calling the hook                                            | The reviewer is set (`alopesmendes`). The reviewer can approve their own run and admins can bypass it, so this is a confirmation step, not an independent review |

The proxy header is trusted only because Render is the sole ingress. Never expose the container
on another port or host that skips Render.

## Personal data

| Field      | Why it is collected                | Classification | Who reads it                      |
|------------|------------------------------------|----------------|-----------------------------------|
| `pseudo`   | shown in the playlist and rosters  | pseudonymous   | participants and admins           |
| `fullname` | so the admin knows who is coming   | **PII**        | admins only, through the roster, history, users list and user detail routes, sent with `no-store` |
| `fullname` of a guest (#75) | so the admin knows who came from the sheet | **PII** | admins only, through the roster and the users routes, sent with `no-store`. Deleted with the guest once their latest event is over |
| `fullname` of a guest pushed by the sheet's script (#87) | the same as the guest import (#75) | **PII** | admins only, through the roster and the users routes, sent with `no-store`. Sent over HTTPS with the sync token, and never written to the script's logs. Deleted with the guest, or when a sheet reset (`replace`, #89) takes their evening away and they have no other evening |
| email address (verification) | to send one code      | **PII**        | **no one: used once in memory, never stored** |
| email address (password reset) | to send one reset link | **PII**    | admins only, in the pending list, until the admin decides; then deleted |

Rules:

- **An admin can delete a user for good.** The pseudo and the full name go with everything attached
  (sign-ups, bans, songs, duet requests), see [DATABASE.md](DATABASE.md). Copies
  [saved in browsers](#saved-data-in-the-browser) are not reached. Refresh tokens are revoked
  first and the sign-in account is removed, so the old access token gets 401. Encrypted backups made
  earlier keep the person for up to 30 days. After a restore, delete them again.
- **No lock-out.** The caller and any other admin account cannot be deleted (409).
- **The email address is not saved.** It is read for one call to the sender, then dropped. It is not in a
  column, a log line, an error message or an answer, and the command that carries it hides it from its
  `repr`. Only a hash of the code is stored, for 10 minutes of use (see [DATABASE.md](DATABASE.md)).
- **A reset email is kept only while its request is pending.** The admin reads it in the pending list.
  Accept and refuse delete it, and so does deleting the account. Encrypted backups made earlier keep it
  for up to 30 days, as for any account.
- Brevo keeps its own sending log, outside this site. Its retention is Brevo's, so check it before
  claiming a number here.
- The users list search is bounded to 120 characters and goes through the ORM, so it is
  parameterized. `%` and `_` are plain characters, not wildcards.
- **Collect the minimum.** Every new PII field must justify itself in the PR description.
- Personal data never reaches logs, error messages, exception reports, or an analytics call.
  One accepted exception: the users list search sends what the admin types, often a full name,
  in the query string of a `GET`. The app writes no access log (`gunicorn` has no
  `--access-logfile`) and the server error log writes no URL, but a platform
  log or the dev server may keep it. Accepted for admins only (#54).
- In production, a 500 or 503 writes one entry to the hosting logs (`ErrorLogFormatter`): status,
  method, route pattern, then each error type with the lines of code it went through. It never writes
  the error message or the path, which can hold a pseudo or a participant id. Local development keeps
  Django's full traceback.
- No third-party trackers, no CDN that sees form contents, no external font that logs IPs.
- The database is on Neon and reachable from the internet, protected by its password and TLS
  (`sslmode=require`). A leaked `DATABASE_URL` is therefore enough to read and change everything:
  reset the role's password in Neon first.
- Neon stores every field above, for dev and prod. GitHub stores the encrypted backups.

## Retention and purge

**Not built.** No purge job exists, so only the backups below are removed today. `docs/DATABASE.md` has the
full table and the open question about `fullname`, which belongs to the person, not to an event.

| Data | Kept until | Removed by |
|---|---|---|
| `ParticipantModel.fullname` | 7 days after the event's `starts_at` | purge job, planned |
| `SongModel` rows (`url`, `title`, owner) | 7 days after `starts_at` | purge job, planned |
| `VerificationCodeModel` rows (a hash, no contact) | while the account is unverified, then 24 hours | the next successful confirmation |
| `DuetRequestModel` rows | 7 days after `starts_at` | purge job, planned |
| `pseudo`, placement, counts | kept, no longer personal once names are gone | n/a |
| Saved data and unsent changes in a browser (pseudos, event titles and places, song links and titles, participant id) | 7 days, or signing out. **Built** | the frontend, at the next visit in that browser |
| Weekly backups, all of the above | 30 days. **Built** | GitHub artifact expiry |

The purge will be a Django management command (`purge_expired_data`, in `adapters/inbound/cli/`)
run on a schedule by the platform's cron. It will be idempotent and log counts, never values.

**A new PII field with no entry in this table is a blocking review finding.**

## Outbound calls

The playlist looks up each song's length, and only that:

- YouTube Data API v3, `googleapis.com`, with the video id from the link.

The server never fetches the link a singer sends, so a link cannot make it call another address.
Each call has a 5-second timeout. A failure means the singer types the length by hand. Calls
send no personal data: no pseudo, no name, no participant id.

The browser also contacts YouTube's embedded player (`youtube.com`, `iframe_api`) when someone
presses play on a song (#81). That is the listener's browser, not the server, so the listener's
IP address and YouTube cookies go to Google. Nothing is sent until play is pressed:
YouTube's script loads on that first press (#97).

The verification code and the password reset link go out through one more call:

- Brevo's HTTPS API, `api.brevo.com`, with the email address, the code or link and the sender. It is the one call
  that sends personal data (the address) outside the site, and only once per code or link.
- The URL is fixed in code, never typed by a person. The timeout is 5 seconds. Any answer other than 2xx
  is a failure, a redirect included, so the API key is never sent to another host. The answer body
  is never read or kept, because it could echo the address.
- A failure counts as a code sent (a timeout may have delivered it) and answers 503 `code_not_sent`
  without the address in the message.
- A reset link that fails to send keeps the request and answers 503 `link_not_sent`, with neither the
  address nor the link in the message.
- Render's free plan blocks SMTP (ports 25, 465, 587), so Django's SMTP backend cannot send in production.
- With `DEBUG` on and no key, the code goes to the console or mailpit. In production a missing key turns
  email off and it is not offered. It never falls back to the console, which would write the code and the
  address to the logs.

## Secrets

- `.env` is gitignored; `.env.example` holds placeholders only and is committed.
- Real values live in GitHub secrets and Render env vars, never in the repo.
- `YOUTUBE_API_KEY` is read from the environment
  only. Empty means the lookup is off. It is never logged, and the lookup error carries the
  song's id, not the key.
- `BREVO_API_KEY` and `EMAIL_FROM` are read from the environment only. Empty means email is off in
  production. Tests blank both (`pytest-env` in `pyproject.toml`), so no test can reach Brevo.
- Brevo's authorised-IP list stays off: Render's outgoing addresses change, so a list would block the
  site at random.
- `KARAOKE_SYNC_TOKEN` is read from the environment only. It is the sheet's script's shared secret (#87).
  It opens the sheet import route and nothing else. Empty means no script can push. It lives in the
  site's environment and in the script's Script Properties, never in the sheet. To rotate it, set a
  new value in both places; the old value stops working at the next push.
- `.claude/settings.json` denies `Read(./.env)` and `Read(./.env.*)`, so Claude never sees them.
- Backups (`backup.yml`) are encrypted with `age` before upload, because the repository is public and its
  artifacts are too. Its three secrets are in the `backup` environment, limited to `master`, so a
  workflow on another branch cannot read them. Whoever can change a workflow on `master` can open the
  backups: accepted, since the same access already deploys the site.
- The backup connects as `backup_reader`, which can only read. If that secret leaks, data can be read
  but not changed.
- If `BACKUP_AGE_KEY` leaks, replace it and delete the existing backup artifacts: a new key does not
  protect files already encrypted with the old one.
- `detect-private-key` runs in pre-commit; `bandit` runs in the ANALYSIS/SECURITY job and `pip-audit` in its own job, both in `ci.yml`.
- A leaked secret is rotated first and cleaned from history second. Rotation is what actually
  fixes it.

## Abuse

**Rate limiting per IP address is not built.** Sign-up, sign-in and every write route accept any number of
requests, so password guessing is limited only by the cost of hashing. The target is 10 requests
a minute per IP on sign-up and sign-in, answered with 429; it is open in `docs/EPICS.md`.

What exists today:

- Global and per-event bans, checked on every request.
- Password reset limits, counted from the participant's row under the same lock as verification:

  | Limit | Value |
  |---|---|
  | Wait between two requests on one account | 60 seconds. A request inside it is dropped silently |
  | Requests on one account | 5 in 24 hours, then a silent refusal |
  | Pending requests on one account | 1. A new request replaces it |
  | Lifetime of a link | 30 minutes, one use, stored as a SHA-256 hash |
- Account verification limits, counted from database rows and not from a cache:

  | Limit | Value |
  |---|---|
  | Lifetime of a code | 10 minutes, one use |
  | Wrong tries per code | 5, counted before the compare in one atomic update, so simultaneous guesses all count |
  | Wait between two codes | 60 seconds |
  | Codes per account | 4 (the first and 3 re-sends), never reset. Then an admin validates |
  | Emails for the whole site | 100 in 24 hours |

  An attacker gets 20 guesses in a million per account, once. Wrong, expired and missing codes get one
  answer, so the answer leaks nothing. Reaching the site limit blocks codes for everyone until it clears;
  the admin can still validate.

  Known gaps of the verification step:

  - Issuing a code locks the participant row first, so two simultaneous requests cannot both pass the
    4-code limit. The lock does nothing on SQLite and has never run on Postgres. The only race test
    covers confirming (`count_try`), and it is skipped on SQLite. No test runs two simultaneous
    `issue_code` calls, so write one and run both against Postgres before relying on the lock.
  - The site-wide count (100 emails a day) is not under a shared lock. Simultaneous requests from
    several accounts can each see 99 and pass the limit by the number of requests.
  - Sign-up has no limit, so a script can make accounts and ask for one code each, using up the 100
    emails a day. Real friends are then blocked until an admin validates them, and the site's Brevo
    sender emails the addresses the script chose, with a fixed text. The per-IP limit above is the
    fix, and a per-recipient limit would need a keyed hash of the address, which is personal data.
  - The 403 `account_unverified` answer has no `Cache-Control: no-store`, unlike the verification routes.
  - Every participant request makes one extra database query, to read `verified_at`.
  - There is no limit per IP address or per recipient. The site-wide limit is the only bound on someone
    typing another person's address.
  - Reset requests are limited per account, not per site. Many accounts can each ask once a day, and the
    admin's pending list fills with requests to clear by hand. The per-account count uses the same row
    lock as verification, so it has the same SQLite and Postgres caveat.
- Database constraints against duplicates: `unique_pseudo_ci` (a pseudo, whatever its case),
  `unique_participation_per_event` (one seat per person), `unique_song_per_event`,
  `unique_duet_per_song`.

## Dependencies

- `uv.lock` is committed. CI installs with `--locked`, so a compromised upstream release cannot
  silently enter a build.
- `pip-audit` runs on every push and weekly on a schedule.
- Dependency bumps go through a PR with a green pipeline. Never a direct push.

## Reporting

This is a private hobby project with no bug bounty. Tell the maintainer directly; do not open a
public issue containing a working exploit.

## See also

- Where authorisation is enforced: [ARCHITECTURE.md](ARCHITECTURE.md)
- Which routes need which check: [API.md](API.md)
- Fields and retention columns: [DATABASE.md](DATABASE.md)
- Automated checks: agent `security-reviewer`, workflow `ci.yml` (ANALYSIS/SECURITY and pip-audit jobs)
