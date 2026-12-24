# pykaraoke

[![Coverage](https://raw.githubusercontent.com/alopesmendes/pykaraoke/python-coverage-comment-action-data/badge.svg)](https://github.com/alopesmendes/pykaraoke/tree/python-coverage-comment-action-data)

*A small private site where friends sign up for karaoke night and pick their songs in advance.*

No app to install. Sign up with a pseudo and a password, sign up to a karaoke night, choose your
songs, see who else is coming.

It is also a **learning project**. Every feature ships with a checklist in
[`docs/learning/`](docs/learning/) of what the code actually taught.

## Status

What is left is in [docs/EPICS.md](docs/EPICS.md).

| Milestone | Scope                                         | State       |
|-----------|-----------------------------------------------|-------------|
| 0         | Docs, CI/CD, AI workflow                      | done        |
| 1         | App skeleton, settings split, i18n            | done        |
| 2         | Sign-up, sign-in, events, placement, bans     | in progress |
| 3         | Playlist, duets, static frontend, purge job   | in progress |

## Quickstart

Full walkthrough (troubleshooting included): [docs/SETUP.md](docs/SETUP.md).

```bash
git clone https://github.com/alopesmendes/pykaraoke.git
cd pykaraoke
cp .env.example .env
make install
make dev            # http://localhost:8000
```

Postgres and a local mail catcher are optional: `make db-up`. Without them the app runs on SQLite
and prints emails to the console.

## Stack

Django 6.1 · Python 3.13+ · PostgreSQL 18 · uv · Ruff · pytest-django

A JSON API (Django REST Framework) and a static frontend in `frontend/`: HTML, CSS and ES modules,
no framework and no build step. How it is structured: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Documentation

| File                                 | Answers                                 |
|--------------------------------------|-----------------------------------------|
| [ARCHITECTURE](docs/ARCHITECTURE.md) | How it is structured, and why           |
| [DATABASE](docs/DATABASE.md)         | Models, constraints, data retention     |
| [API](docs/API.md)                   | Routes, payloads, status codes          |
| [SECURITY](docs/SECURITY.md)         | Link access, personal data, secrets     |
| [AI-WORKFLOW](docs/AI-WORKFLOW.md)   | How Claude Code is wired into this repo |
| [EPICS](docs/EPICS.md)               | Roadmap as checkboxes                   |
| [learning/](docs/learning/)          | What to learn from each feature         |
| [SETUP](docs/SETUP.md)               | Fresh clone to a running dev server     |
| [CI-CD](docs/CI-CD.md)               | What each workflow does, what's missing |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Short version: branch, `make check`, open a PR.

## License

MIT. See [LICENSE](LICENSE).
