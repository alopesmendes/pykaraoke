# Security

*What pykaraoke protects, how, and what it deliberately does not protect.*

## Threat model

A private site for one group of friends, holding real names and contact details. Realistic risks,
in order:

1. The link leaks (forwarded, screenshotted, indexed) and a stranger signs up or cancels seats.
2. Personal data lingers for years after a night nobody remembers.
3. A secret ends up committed to a public GitHub repository.
4. Someone floods the sign-up form and fills the event with junk.

Explicitly **not** in the threat model: a targeted attacker, insider threat, DDoS.

## Access control

Access is one unguessable link per event. Participants sign in to the JSON API with a pseudo and a password. The password is stored only as a salted hash, never as typed.

```mermaid
sequenceDiagram
  participant U as Visitor
  participant D as Django
  participant S as services.py
  U->>D: GET /e/<token>/sign-up/
  D->>D: constant-time lookup of AccessLink
  alt token unknown or expired
    D-->>U: 404 (never 403)
  else valid
    D-->>U: 200 sign-up form
    U->>D: POST + CSRF token
    D->>D: re-check token server-side
    D->>S: reserve_seat(event, ...)
    S-->>D: Participant
    D-->>U: 302 overview + toaster
  end
```

Rules:

- Tokens are `secrets.token_urlsafe(32)`. Never a sequential id, never derived from event data.
- Lookups use a constant-time comparison; a timing difference is a slow token oracle.
- An unknown, expired, or unauthorised token gets **404, not 403**. A 403 confirms the event exists.
- **Every state-changing request re-checks the token server-side.** The session identifies which
  participant you are, as a convenience; it is not the security boundary.
- Rotating an event's token revokes every copy of the old link. That is the "kick someone out"
  mechanism.
- Admin routes require `request.user.is_staff` via Django's real auth, and return 404 to everyone
  else.
- A ban is checked on every participant request, not only at sign-in. An access token lasts 10
  minutes and cannot be revoked, so the ban is the only thing that stops it. A global ban answers
  401 at sign-in with the wrong-password body, so it cannot be used to probe pseudos.

### Tokens in the browser and cross-origin calls

The frontend (`frontend/`, planned in issue #43) keeps the access and refresh tokens in
`localStorage`. That is a known trade-off, and the choice to accept it:

- `localStorage` is readable by **any script running on the page**. A script injected through a
  future XSS bug could read both tokens. The frontend therefore never puts API or user data into
  `innerHTML`, and every user string goes in with `textContent`.
- The refresh token lasts 7 days and rotates on every use. Once either copy of a stolen token is
  used, the other stops working, so the theft shows at the victim's next refresh.
- The access token lasts 10 minutes. The frontend renews it silently with the refresh token and
  signs the user out when the refresh fails.
- Moving the tokens to `HttpOnly` cookies is the stronger option. It needs CSRF protection on
  every state-changing route and a same-site setup, so it is not done here. Revisit with the first
  public deployment.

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
| `ALLOWED_HOSTS`                               | the real hostnames, never `["*"]`                   |
| `SECURE_SSL_REDIRECT`                         | `True`                                              |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | `True`                                              |
| `SESSION_COOKIE_HTTPONLY`                     | `True`                                              |
| `SECURE_HSTS_SECONDS`                         | `31536000`, with `INCLUDE_SUBDOMAINS` and `PRELOAD` |
| `X_FRAME_OPTIONS`                             | `DENY`                                              |
| `SECURE_CONTENT_TYPE_NOSNIFF`                 | `True`                                              |
| `CSRF_TRUSTED_ORIGINS`                        | the real origins                                    |

CSRF protection is on for every POST. The confirmation modal submits a real form with
`{% csrf_token %}`, not a link.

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
| `pseudo`   | shown on the overview and rosters  | pseudonymous   | participants and admins           |
| `fullname` | so the admin knows who is coming   | **PII**        | admins only, through the roster and history routes, sent with `no-store` |

Rules:

- **Collect the minimum.** Every new PII field must justify itself in the PR description.
- Personal data never reaches logs, error messages, exception reports, or an analytics call.
- No third-party trackers, no CDN that sees form contents, no external font that logs IPs.
- The database lives on a private network; it is never exposed to the public internet.

## Retention and purge

| Data                                | Kept until                                   | Removed by                 |
|-------------------------------------|----------------------------------------------|----------------------------|
| `AccessLink.token`                  | `expires_at`                                 | purge job blanks the token |
| `Participant.full_name`, `.contact` | `starts_at` + 7 days                         | purge job                  |
| `SongModel` rows (`url`, `title`, owner) | `starts_at` + 7 days                     | purge job                  |
| `DuetRequestModel` rows             | `starts_at` + 7 days                         | purge job                  |
| `pseudo`, `status`, counts          | kept, no longer personal once names are gone | n/a                        |

The purge is a Django management command (`purge_expired_data`) run on a schedule by the platform's
cron. It is idempotent and logs counts, never values.

**A new PII field with no entry in this table is a blocking review finding.**

## Outbound calls

The playlist looks up each song's length, and only that:

- YouTube Data API v3, `googleapis.com`, with the video id from the link.
- Spotify, `accounts.spotify.com` for a client-credentials token and `api.spotify.com` for the track.

The server never fetches the link a singer sends, so a link cannot make it call another address.
Each call has a 5-second timeout. A failure means the singer types the length by hand. Calls
send no personal data: no pseudo, no name, no participant id.

## Secrets

- `.env` is gitignored; `.env.example` holds placeholders only and is committed.
- Real values live in GitHub secrets and Render env vars, never in the repo.
- `YOUTUBE_API_KEY`, `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET` are read from the environment
  only. Empty means the lookup is off. They are never logged, and the lookup error carries the
  song's id, not the key.
- `.claude/settings.json` denies `Read(./.env)` and `Read(./.env.*)`, so Claude never sees them.
- `detect-private-key` runs in pre-commit; `bandit` runs in the ANALYSIS/SECURITY job and `pip-audit` in its own job, both in `ci.yml`.
- A leaked secret is rotated first and cleaned from history second. Rotation is what actually
  fixes it.

## Abuse

- Sign-up, status-update and cancel routes are rate-limited per IP and per token (target: 10
  requests/minute). Without this, one link in a group chat is an open write endpoint.
- Exceeding the limit returns 429.
- The submit button disables on submit so a double-click cannot double-book a seat; the
  `unique_pseudo_per_event` constraint is the real guarantee.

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
