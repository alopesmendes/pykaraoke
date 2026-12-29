# pykaraoke

Private Django site where a group of friends sign up for karaoke nights and pick their songs.
A learning project: **understanding the code matters as much as shipping it.**

## Stack

Django 6.1 · Python 3.13+ · PostgreSQL 18 (SQLite locally is fine) · uv · Ruff · pytest-django ·
Django REST Framework for the HTTP API. Hexagonal architecture, see [Architecture](#architecture).

## Hard rules

Permissions (git, `gh`, `.env`) live in `.claude/settings.json`; these rules cover the rest.

1. **Config keys come from `.env.example`.** It is the only env file to learn from.
2. **Business logic goes in the domain or in a use case**, never in a view, a serializer, a
   template, an ORM model or `composition/`. See [Architecture](#architecture).
3. **Every behaviour change updates the doc that owns it**: see the table in the `docs-writing`
   skill. And `CHANGELOG.md` under `## [Unreleased]`.
4. **Every feature ends with `/learning-checklist`.** Shipped-but-not-understood is not done.
5. **Skills stay under 200 lines.** Register new ones here and in `docs/AI-WORKFLOW.md`.
6. English for code, docs and commits. French (then Japanese) for user-facing strings, via i18n.
7. **Issue and PR state belongs to `issue-orchestrator`.** Labels, draft and ready, and ticked
   boxes change only through it. No code before the Tests checklist is validated, and no code
   before the draft PR exists.

## Working principles

1. **Don't assume.** If a specification is missing, ask for it. Surface trade-offs before
   choosing between approaches, instead of picking silently.
2. **Minimum code, nothing speculative.** Solve the problem in front of you. Don't build a whole
   architecture for a small problem: no bazooka for a fist fight.
3. **Touch only what you must.** Every changed line should trace back to the request. Leave
   unrelated code, comments and formatting alone.
4. **Define success criteria.** State how the work is verified before starting. Loop until the
   criteria pass, while still respecting the other principles on every iteration.

## Architecture

Hexagonal (ports and adapters). The core is `domain/` and `application/`; everything that talks to
the outside world is in `adapters/`. Dependencies point inward.

| Part              | Path                                   | May import                              | Holds                             |
|-------------------|----------------------------------------|-----------------------------------------|-----------------------------------|
| Domain            | `domain/<context>/`                    | Python standard library only            | entities, rules, exceptions       |
| Application       | `application/<context>/`               | domain                                  | use cases, their inputs, ports    |
| Inbound adapters  | `adapters/inbound/{api,cli}/`          | application, domain, `composition/`, Django, DRF | views, serializers, urls, commands |
| Outbound adapters | `adapters/outbound/{db,security,external}/` | application, domain, Django, SDKs  | models, mappers, repositories     |
| Wiring            | `pykaraoke/composition/`               | everything                              | builds use cases, transactions    |

1. **Domain and application import no Django and no DRF**, and nothing from `adapters/`.
2. **An entity checks its own invariants in `__post_init__`**: what is always true of it, from its
   own fields only. Rules that need the clock, other records or raw input go in `rules/` or a use case.
3. **A use case receives its ports in `__init__`** and does one thing in `execute`.
4. **Outbound adapters map, they do not decide.** Mappers translate rows to entities, repositories query.
5. **Inbound adapters translate, they do not decide.** A view parses input, calls one `composition/`
   function with a command or query, and renders the result. No business rule and no ORM query.
6. **The frontend decides no business rules.** A client may check input for UX, but the rule is
   enforced in domain or application, and the API returns the outcome.
7. **Tests mirror the source folders.** `tests/domain/` and `tests/application/` run without a
   database. `tests/test_architecture.py` checks the import boundaries.

## Naming and placement

**One thing per file, and the file name ends with what the thing is.** Full table and reasons:
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#naming-and-placement).

| Thing          | File                                          | Name inside                               |
|----------------|-----------------------------------------------|-------------------------------------------|
| Entity         | `domain/<context>/entities/song_entity.py`    | `Song`                                    |
| Port           | `application/<context>/ports/repositories/song_repository.py` | `SongRepository`          |
| Use case       | `application/<context>/use_cases/<feature>/add_song_use_case.py` | `AddSongUseCase`                          |
| Input          | `application/<context>/commands/<feature>/add_song_command.py`, or `queries/` | `AddSongCommand`, `GetBudgetQuery` |
| Result         | `application/<context>/results/<feature>/budget_result.py` | `Budget`                                  |
| ORM model      | `adapters/outbound/db/<context>/models/song_model.py` | `SongModel`                       |
| Adapter        | `.../repositories/song_repository_impl.py`  | `SongRepositoryImpl`                    |
| Row mapper     | `.../mappers/song_mapper.py`                  | `to_song_entity()`                        |
| Wiring         | `pykaraoke/composition/<feature>_composition.py` | `add_song(command)`; adapters in `adapter_factories.py` |
| API files      | `song_views.py`, `song_serializers.py`, `song_responses.py`, `song_mapper.py` | one file per resource |
| Test           | `test_add_song_use_case.py`                   | `test_<what happens>[_when_<condition>]`  |
| Fake           | `tests/fakes/repositories/fake_song_repository.py` | `FakeSongRepository`                 |

Import from the module that defines a name. `__init__.py` files stay empty, except `models/`,
where Django requires the re-export.

## Commands

```bash
make install     # uv sync
make dev         # runserver
make test        # pytest
make lint        # ruff check + ruff format --check
make audit       # bandit + pip-audit + manage.py check --deploy
make check       # the full local gate, run before every PR
make db-up       # docker compose: postgres + mailpit
```

## Where to look

| Need                                      | Use                                                  |
|-------------------------------------------|------------------------------------------------------|
| Models, ORM, migrations, N+1              | skill `django-backend`                               |
| Views, serializers, routes                | skill `django-backend`, then `docs/API.md`           |
| Where should this code live?              | `docs/ARCHITECTURE.md`, skill `django-backend`       |
| Python style, type hints, exceptions      | skill `django-backend`                               |
| Writing tests                             | skill `testing`                                      |
| Did it actually pass?                     | agent `verifier`                                     |
| Convention review before a PR             | agent `verifier`                                     |
| Auth, tokens, personal data               | agent `security-reviewer` + `docs/SECURITY.md`       |
| CI, workflows, secrets                    | skill `github-actions`                               |
| Docker, env vars, deploy                  | skill `devops`                                       |
| Responsive, resizable or zoomed UI        | skill `responsive-components`, then `docs/FRONTEND.md` |
| Writing or updating docs                  | skill `docs-writing` → agent `doc-writer`            |
| Phrasing an explanation, PR text, comment | skill `docs-writing`                                 |
| "Does this API really work that way?"     | agent `doc-lookup`                                   |
| Launch an issue's Requirements            | `/karaoke-issue-launch` → agent `issue-orchestrator` |
| Guided walkthrough of a feature, by level | `/guide [level]` → skill `guide`                     |
| Verify a guided session                   | `/guide verify` → skill `guide`                      |
| Issue state, draft PR, labels, ready      | agent `issue-orchestrator`                           |
| Finished a feature                        | `/learning-checklist`                                |

## Docs

| File                                         | Answers                                  |
|----------------------------------------------|------------------------------------------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How is it structured, and why            |
| [docs/DATABASE.md](docs/DATABASE.md)         | Models, constraints, retention           |
| [docs/API.md](docs/API.md)                   | Routes, payloads, status codes           |
| [docs/FRONTEND.md](docs/FRONTEND.md)         | The static frontend: pages, modules, i18n, tokens |
| [docs/SECURITY.md](docs/SECURITY.md)         | Access, PII, purge, secrets              |
| [docs/AI-WORKFLOW.md](docs/AI-WORKFLOW.md)   | How to work with Claude here             |
| [docs/EPICS.md](docs/EPICS.md)               | What is built, what is next              |
| [docs/learning/](docs/learning/)             | What to learn from each feature          |
| [docs/SETUP.md](docs/SETUP.md)               | Fresh clone to a running dev server      |
| [docs/CI-CD.md](docs/CI-CD.md)               | What each workflow does, what's missing  |

## Layout

One folder per `<context>` in domain, application and adapters.

```
pykaraoke/                   # repository root
    pykaraoke/               # settings, urls, composition/, wsgi/asgi
    domain/<context>/        entities/  rules/  exceptions/
    application/<context>/
        ports/               repositories/  gateways/  security/
        use_cases/<feature>/ one file per use case
        commands/<feature>/  queries/<feature>/   one file per input
        results/<feature>/   one file per output a use case builds (`budget_result.py`)
    adapters/
        inbound/api/         <context>/{views,serializers,responses,mappers}/, urls.py
        inbound/cli/         management/commands/ (a Django app, so Django finds them)
        outbound/            db/<context>/{models,mappers,repositories}/, security/, external/
    tests/                   domain/  application/  adapters/  fakes/
    frontend/                static pages and ES modules
    docs/                    # the files in Docs
    manage.py
.claude/     8 skills, 5 agents, 3 commands, permissions, format hook
```
