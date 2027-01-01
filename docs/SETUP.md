# Setup

*Fresh clone to a running dev server, step by step.*

## Prerequisites

| Tool | Required | Why |
|---|---|---|
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | yes | Python, the venv, and every dependency: one tool |
| git | yes | obviously |
| [Docker](https://docs.docker.com/get-docker/) + Compose | optional | Postgres + mailpit locally, instead of SQLite + console email |

Nothing else. No system Python version to manage: `uv` installs the interpreter
`pyproject.toml` asks for (`>=3.13`) if it isn't already on your machine.

## 1. Clone

```bash
git clone https://github.com/alopesmendes/pykaraoke.git
cd pykaraoke
```

## 2. Configure your environment

```bash
cp .env.example .env
```

Then generate a real secret key and put it in `.env`:

```bash
uv run python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Replace `DJANGO_SECRET_KEY=change-me` with the generated value. Everything else in `.env.example`
already has a working local default:

| Variable | Default | Change it when |
|---|---|---|
| `DJANGO_SECRET_KEY` | `change-me` (must replace) | never commit a real one, dev-only |
| `JWT_SIGNING_KEY` | `change-me` (dev only) | production refuses a key under 32 bytes. Generate one with `uv run python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | rarely, for local dev |
| `DATABASE_URL` | blank → SQLite | you want Postgres, see step 5 |
| `EMAIL_URL` | blank → console backend | you want mailpit, see step 5 |
| `YOUTUBE_API_KEY` | blank → type song lengths by hand | you want the playlist to look lengths up on YouTube |
| `BREVO_API_KEY`, `EMAIL_FROM` | blank → the code is printed to the terminal in dev, and email is off in production | you want real verification emails, see [Verification emails](#verification-emails) |
| `FRONTEND_ORIGIN` | blank → password reset emails are off in production. Dev uses `http://localhost:5500` | you want reset emails, see [Password reset emails](#password-reset-emails) |

`.env` is gitignored and `.claude/settings.json` denies Claude from ever reading it. Real
secrets never need to pass through an AI session.

`DEBUG` is no longer an env var: `manage.py` defaults `DJANGO_SETTINGS_MODULE` to
`pykaraoke.settings.dev`, `wsgi.py`/`asgi.py` (the deploy entrypoints) default to `.prod`, and
DEBUG is hardcoded in whichever one loads. Override `DJANGO_SETTINGS_MODULE` yourself only to
run one against the other's settings on purpose.

Two optional keys exist beyond the table: `CSRF_TRUSTED_ORIGINS` (comma-separated, scheme
included, e.g. `https://example.onrender.com`; needed behind a proxy) and `ENABLE_API_DOCS`
(serves `/api/schema/` and `/api/docs/`; on by default in dev, off elsewhere unless set).

## 3. Install

```bash
make install
```

Runs `uv sync --all-groups` (creates `.venv`, installs every dependency group) and
`uv run pre-commit install` (activates the local git hook from `.pre-commit-config.yaml`).

## 4. Run migrations

```bash
make migrate
```

Applies the migrations of the `karaoke` app and Django's built-in ones (admin, auth, sessions, ...)
to `db.sqlite3`.

## 5. (Optional) Start Postgres + mailpit

Skip this to keep using SQLite and the console email backend. That's a complete, working setup.

```bash
make db-up
```

Then in `.env`:

```bash
DATABASE_URL=postgres://pykaraoke:pykaraoke@localhost:5432/pykaraoke
EMAIL_URL=smtp://localhost:1025
```

Re-run `make migrate` after switching. SQLite and Postgres are separate databases. Mailpit's web
UI is at <http://localhost:8025>; `make db-down` stops both containers (data survives; `docker
compose down -v` wipes it).

Compose moved from Postgres 17 to 18 with a new volume, so a database from before starts empty: run
`make migrate` again. The old volume is still there, `docker volume ls` shows it ending in `_pgdata`.

> **Verified paths**: the SQLite default is the everyday path. The production `Dockerfile` was
> built and its container health check passed locally. TODO(verify): `make db-up` (Postgres +
> mailpit) was not re-run for this change.

## 6. Run the dev server

```bash
make dev
```

Visit <http://localhost:8000/admin/>. Django's admin login page should load. There's no
superuser yet:

```bash
make superuser
```

## 7. Before opening a PR

```bash
make check
```

Runs lint, tests, and the security audit. The same gates CI runs in the LINT, TEST and
ANALYSIS/SECURITY jobs of `ci.yml`. See [CI-CD.md](CI-CD.md) for what each one actually checks.

## Verification emails

A new account must type a 6-digit code before it can use the site. In dev you need nothing: with
`DEBUG` on and no key, the code is printed in the terminal running `make dev` (or goes to mailpit when
`EMAIL_URL` is set). Production sends through [Brevo](https://www.brevo.com/) over HTTPS, because
Render's free plan blocks the SMTP ports.

| Step | What to do | Why |
|---|---|---|
| 1 | Create a Brevo account (the free plan sends 300 emails a day) | The site's own cap is 100 a day, so it stays inside the plan |
| 2 | Add and verify a sender address in Brevo | `EMAIL_FROM` must be a verified sender, or Brevo refuses the send |
| 3 | Create an API key in the Brevo account | It is `BREVO_API_KEY` |
| 4 | In Brevo's security settings, turn the authorised IP list **off** | Render's outgoing addresses change, so a list would block the site at random |
| 5 | Set `BREVO_API_KEY` and `EMAIL_FROM` as Render environment variables, on dev and prod | Never in the repo or in `.env.example` |
| 6 | Sign up with a real address on dev and check the email arrives | The only test that reaches the provider is yours |

- Until step 5, production offers no way to receive a code, and an admin validates each new account
  (`POST /api/admin/participants/<id>/verification/`, or the "Valider le compte" button).
- The first admin of a fresh site: `python manage.py make_admin <pseudo>` also validates the account.
- Take the admin role away with `python manage.py demote_admin <pseudo>`. The account's tokens stop working
  at once, and it signs in again to get tokens without the role.
- Without an own domain, Brevo may replace a free sender address (a Gmail one, say) with one on its
  domain, and the email is more likely to land in spam. An own domain fixes it.
- Existing accounts count as verified: migration `0007` sets `verified_at` for them.

## Password reset emails

A reset link is the frontend's page address, so the server needs the frontend's origin and nothing more.
The origin is not a secret.

| Step | What to do | Why |
|------|------------|-----|
| 1 | Set `FRONTEND_ORIGIN` on the dev and prod Render services to the static site, for example `https://pykaraoke.onrender.com` | The link is this origin plus `/reset-password.html`. Scheme and host only, no path |
| 2 | Check `BREVO_API_KEY` and `EMAIL_FROM` (see [Verification emails](#verification-emails)) | The reset emails use the same sender |

- Until step 1 is done, production reset emails are off. Accept answers 503 `reset_unavailable` and the request stays.
- In dev, `FRONTEND_ORIGIN` defaults to `http://localhost:5500`, where `python -m http.server 5500 -d frontend` serves the frontend.

## Keep prod awake

Render's free plan puts a service to sleep after 15 minutes idle, and the next visitor waits up to
about a minute. A free job on [cron-job.org](https://cron-job.org/) calls prod often enough to prevent
it in the day. Nothing in the repo creates this job: redo it by hand if the account or the site changes.

| Setting | Value | Why |
|---|---|---|
| URL | `https://pykaraoke-prod.onrender.com/health/` | It runs no query, so the database still sleeps. Not `/robots.txt`: Render answers that one without waking the site |
| Crontab expression | `*/10 0,8-23 * * *` | Every 10 minutes from 08:00 to 00:50, under the 15-minute limit |
| Time zone | `Europe/Paris` | The hours above are local, summer and winter |
| Notifications | email on failure | It tells you prod is down |

- Do not add dev, and do not run it all night: dev and prod share 750 free hours a month
  ([CI-CD.md](CI-CD.md#whats-missing)).
- The 08:00 call may fail. cron-job.org waits 30 seconds at most, and waking can take longer. The
  08:10 call passes.
- cron-job.org turns a job off after more than 25 failures in a row. Turn it back on after a long outage.

## Static files

| Setting                   | Value                           | Meaning                                                 |
|---------------------------|---------------------------------|---------------------------------------------------------|
| `STATIC_URL`              | `static/`                       | URL prefix the browser requests CSS, JS and images from |
| `STATIC_ROOT`             | `staticfiles/` (under the repo) | where `collectstatic` copies every app's static files   |
| `STORAGES["staticfiles"]` | WhiteNoise compressed manifest  | adds a content hash to each filename and gzips it       |

WhiteNoise serves `STATIC_ROOT` from gunicorn itself, so there is no CDN and no nginx to set up.
Run the collection step before any production run:

```bash
make collectstatic
```

It uses the prod settings on purpose, because the manifest only behaves like production when
`DEBUG` is off. `staticfiles/` is gitignored. `make check` runs it too, so a broken static
pipeline fails locally before CI.

## Troubleshooting

| Error                                                                  | Cause                                                                            | Fix                                                                          |
|------------------------------------------------------------------------|----------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| `ImproperlyConfigured: Set the DJANGO_SECRET_KEY environment variable` | no `.env`, or it wasn't copied from `.env.example`                               | step 2                                                                       |
| `OperationalError: connection to server ... refused` on `migrate`      | `.env` has a `DATABASE_URL` pointing at Postgres, but `make db-up` was never run | run `make db-up`, or blank `DATABASE_URL` to fall back to SQLite             |
| A new account is stuck on the verification page and no code comes | `BREVO_API_KEY` or `EMAIL_FROM` is missing in production, or the sender is not verified in Brevo, or Brevo's authorised IP list is on | [Verification emails](#verification-emails); meanwhile an admin validates the account |
| Admin accepts a reset and gets 503 `reset_unavailable` | `FRONTEND_ORIGIN` is blank in production | [Password reset emails](#password-reset-emails) |
| A reset link opens the wrong site | `FRONTEND_ORIGIN` names another site | Fix the value. Links already sent keep the old origin, so the person asks again |
| `ModuleNotFoundError` after pulling new changes                        | dependencies changed and `.venv` is stale                                        | `make install` again                                                         |
| A commit is rejected or silently rewritten                             | the local git hooks (`pre-commit`, `prepare-commit-msg`) are doing their job     | see [CONTRIBUTING.md](../CONTRIBUTING.md) for the commit format they enforce |

## See also

- What each `make` target actually runs: the `Makefile`, or `make help`
- Env vars, Docker, and the Render deploy flow in depth: skill `devops`
- The CI pipeline these same checks run in: [CI-CD.md](CI-CD.md)
