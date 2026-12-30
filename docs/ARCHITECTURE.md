# Architecture

*How pykaraoke is structured, and why it is structured that way.*

## Request flow

```mermaid
flowchart LR
  B[Browser] -->|HTTP JSON| V[inbound adapter: view]
  V -->|command or query| C[composition/]
  C -->|builds and runs| U[use case]
  U -->|calls| P[port]
  P -.implemented by.-> R[outbound adapter]
  R --> DB[(PostgreSQL)]
```

This is hexagonal architecture, also called ports and adapters. The **core** (`domain/` and
`application/`) holds the rules and imports no framework. A **port** is an interface the core needs,
such as "store a song". An **adapter** connects a port, or the core, to a real technology. **Inbound**
adapters call the core (the HTTP API). **Outbound** adapters are called by it (the database, the
song metadata service).

A use case has no abstract class on its inbound side: the class itself is what callers use.

`tests/test_architecture.py` enforces the dependency rule on every import line: `domain/` imports
the standard library and itself, `application/` adds `domain/`, inbound never imports outbound,
and outbound never imports inbound or `composition/`.

## Project layout

```
pykaraoke/                 # settings, urls, composition/ (wiring and transactions)
domain/karaoke/
  entities/                # one entity per file
  rules/                   # account_rules.py, event_rules.py, playlist_rules.py
  exceptions/              # one file per resource
application/karaoke/
  ports/
    repositories/          # one port per file
    gateways/  security/
  use_cases/
    accounts/  events/  playlist/    # one use case per file, plus shared checks
  commands/  queries/  results/      # one input or output per file, same feature folders
adapters/
  inbound/
    api/karaoke/           # urls, authentication, permissions
      views/  serializers/  responses/  mappers/      # one file per resource
    api/health/  api/docs/  api/guards.py
    cli/                   # management commands: place_due_events, make_admin, demote_admin
  outbound/
    db/karaoke/            # Django app: models/, mappers/, repositories/, ...
    security/              # password hasher, token issuer
    external/              # song metadata gateway
    observability/         # server error log formatter
tests/                     # domain/, application/, adapters/ mirror the source; fakes/
frontend/                  # static pages, see FRONTEND.md
```

The Django app label is `karaoke`, whatever the folder path, so table names and migration history
do not depend on where the app lives. `adapters.inbound.cli` is a second Django app with no model.
It exists because Django only finds management commands inside an installed app, and a command is
an inbound adapter: it calls `composition/` like a view does.

**One app, not many.** The whole domain is a handful of models. Splitting it into several Django
apps would add import ceremony and buy nothing.

## Where a rule goes

| The rule | Goes in | Example |
|---|---|---|
| Is always true of one object, from its own fields | the entity's `__post_init__` | capacity is at least 1 |
| Applies to one action, or needs the clock or input | `rules/`, called by a use case | password strength, manual song length |
| Needs other records | a use case | the invites fit in the seats left |

`__post_init__` also runs when a mapper loads a row and on `dataclasses.replace`. So an invariant
must hold for all stored data: tightening one needs a data migration first. A limit on new input
only, such as the 6-hour maximum, therefore stays out of the entity.

Informed by [Microsoft's domain validation guide](https://learn.microsoft.com/en-us/dotnet/architecture/microservices/microservice-ddd-cqrs-patterns/domain-model-layer-validations)
and [Always-Valid Domain Model](https://enterprisecraftsmanship.com/posts/always-valid-domain-model/).

## Naming and placement

**One thing per file, and the file name ends with what the thing is.**

| Thing | File | Class or function |
|---|---|---|
| Entity | `<name>_entity.py` | `Song`. Its enums and constants live in the same file |
| Rules | `rules/<subject>_rules.py` | plain functions |
| Exceptions | `<resource>_exceptions.py` | `SongNotFound` |
| Port | `<name>_repository.py`, `<name>_gateway.py` | `SongRepository`, `SongMetadataGateway` |
| Use case | `<verb>_<noun>_use_case.py` | `AddSongUseCase.execute()` |
| Its input | `commands/<feature>/<verb>_<noun>_command.py`, `queries/<feature>/..._query.py` | `AddSongCommand` changes state, `GetBudgetQuery` only reads |
| Its output | `results/<feature>/<name>_result.py` | named after the thing: `EventRoster`, `Budget`. A use case that returns only an entity or a port type has none |
| Adapter (implements a port) | `<port file>_impl.py`; the folder says which technology (`db/`, `security/`, `external/`) | `SongRepositoryImpl`, `SongMetadataGatewayImpl` |
| ORM model | `<name>_model.py` | `SongModel` |
| Row mapper | `db/<context>/mappers/<resource>_mapper.py` | `to_song_entity()` |
| Wiring | `composition/<feature>_composition.py`, `composition/adapter_factories.py` | `add_song()`, `song_repository()` |
| Management command | `adapters/inbound/cli/management/commands/<name>.py` | `Command`, the name Django requires |
| API files | `<resource>_views.py`, `_serializers.py`, `_responses.py`, `_mapper.py` | `SongResponse`, `to_song_response()` |
| Test file | `test_<source file name>.py` | API tests are named for the flow: `test_bans_api.py` |
| Test function | | `test_<what happens>[_when_<condition>]` |
| Fake | `tests/fakes/<kind>/fake_<port file>.py` | `FakeSongRepository` |

Names that Django fixes keep their name: `apps.py`, `urls.py`, `models/`, `migrations/`,
`management/commands/`. Serializer class names are part of the public OpenAPI schema, so renaming
one changes the schema.

Sources agree on the direction of dependencies, not on folder or file names. These names are this
project's choice, informed by
[Hexagonal Architecture with Django](https://medium.com/@andremrufino/hexagonal-architecture-with-django-fundamentals-and-comparison-with-clean-architecture-38d74608d961),
[chess-octane/hexagonal-python](https://github.com/chess-octane/hexagonal-python),
[Cosmic Python's project structure](https://www.cosmicpython.com/book/appendix_project_structure)
and [Google on descriptive test names](https://testing.googleblog.com/2014/10/testing-on-toilet-writing-descriptive.html).

## Why a JSON API and a static frontend

The first plan was server-rendered Django pages (MTV). What is built is a JSON API
(`adapters/inbound/api/`) and a static frontend (`frontend/`, see [FRONTEND.md](FRONTEND.md)).
Django renders no page: the admin site and `/health/` are its only non-API routes.

The backend owns every business rule and publishes the contract as an OpenAPI schema
(drf-spectacular, `ENABLE_API_DOCS`). The frontend displays, and may check input for the user's
comfort, but a rule that only the browser enforces is not a rule. When a limit changes, the domain
changes and the frontend follows.

| Django gives for server-rendered pages | Here |
|---|---|
| Forms and validation | DRF serializers check shape; the domain checks rules |
| Sessions and CSRF | JWT bearer tokens, no cookie for the API |
| `django.contrib.messages` | JSON errors; the frontend shows them in its toaster |
| Template i18n | `gettext_lazy` for API messages, `frontend/locales/` for the pages |

## What goes where

| Logic | Home |
|---|---|
| A rule about values: seats, time share, song links | `domain/<context>/rules/` |
| An invariant of one entity | the entity's `__post_init__` |
| A rule that needs stored data, or a state change | a use case |
| A step shared by several use cases | its own use case, with one `execute` |
| A database invariant | `Meta.constraints` on the model |
| Shape of user input | serializer |
| Status codes and error messages | view |
| Transaction boundary | `composition/` |

Use cases exist so that business rules are testable without HTTP or a database: the application
tests pass fake repositories to the same classes the site runs.

## Dependency injection

A use case receives its ports in `__init__` and never creates them. `pykaraoke/composition/` is
the **composition root**: the one place that knows which adapter fills each port.

| File | Holds |
|---|---|
| `adapter_factories.py` | one function per port, returning the real adapter |
| `accounts_composition.py`, `events_composition.py`, `playlist_composition.py` | one function per use case: build it, set the transaction, run it |

To replace an adapter, change its factory. Views, authentication and management commands call the
wiring functions with a command or query.

- **No DI library.** Plain functions can be followed by clicking through, and Django has no
  container of its own.
- **Built per call, not at import.** Nothing is wired before a test can replace it.
- **Views do not build use cases.** They would have to import outbound adapters, and each caller
  would repeat the wiring and the transaction.

Sources: [Mark Seemann, Composition Root](https://blog.ploeh.dk/2011/07/28/CompositionRoot/),
[Cosmic Python, chapter 13](https://www.cosmicpython.com/book/chapter_13_dependency_injection.html)
and [Django repositories and services](https://dev.to/soldatov-ss/django-without-the-mess-repositories-for-data-services-for-rules-k8e).

## Access model

Participants sign up with a pseudo and a password and call the API with a JWT bearer token. There
is no event link. Admins are participants with the admin role (`make_admin` sets it, and the staff
flag with it).

```mermaid
flowchart TD
  R[Request with a bearer token] --> T{Token valid?}
  T -->|no| U[401, or 404 on admin routes]
  T -->|yes| G{Globally banned?}
  G -->|yes| U
  G -->|no| A{Admin route?}
  A -->|yes, not admin| N[401 if signed in, else 404]
  A -->|no, or admin| C{Use case: event open,<br/>not banned, going?}
  C -->|no| N
  C -->|yes| OK[200]
```

An unknown or closed event answers 404, so the API does not confirm that it exists. Details,
token lifetimes and the browser storage trade-off are in [SECURITY.md](SECURITY.md).

## Internationalisation

Documentation, code and commits are in **English**. User-facing strings are **French by default**,
with Japanese as a secondary locale. That is the audience, per the spec.

Every message the API sends goes through `gettext_lazy`. The frontend has its own files,
`frontend/locales/fr.json` and `ja.json`, checked by `npm run i18n`. A string gets its translation
in the commit that introduces it: retro-fitting means touching every page again.

## Boundaries this project will not cross

- No OAuth. Passwords exist only for participant sign-in, stored as salted hashes.
- No frontend framework, no bundler, no client-side router.
- No background worker queue. Scheduled work is a management command run by cron:
  `place_due_events` today, the data purge once it is built.
- No multi-tenancy. One group of friends, many events.

## Compared with the usual Django clean architecture write-up

[Clean Architecture in Django](https://shiladityamajumder.medium.com/clean-architecture-in-django-a-practical-real-world-project-structure-1f4c89e402f0)
(`domain/`, `application/` with `services.py` and `interfaces.py`, `infrastructure/`, `interface/`)
is the shape this project already has, under other names.

| Article | Here | Why it differs |
|---|---|---|
| `application/<ctx>/services.py`, a class with `execute` | `use_cases/<feature>/<verb>_<noun>_use_case.py` | the same thing, one file each. No second "service" layer is added |
| `interfaces.py` | `ports/repositories/`, `gateways/`, `security/`, one ABC per file | a fake per port in `tests/fakes/` |
| The view builds the repository and the gateway | `composition/` builds them and owns the transaction | a view that imports an outbound adapter cannot be tested without it |
| `OrderModel` in `interface/` | models in `adapters/outbound/db/` | the article's `infrastructure/` imports from `interface/`, against its own rule |
| `infrastructure/`, `interface/` | `adapters/outbound/`, `adapters/inbound/` | names say which side calls which |
| Dependency rule stated | `tests/test_architecture.py` | a rule nobody checks is a wish |

Not taken from it: the order example reads item prices from the request body, so the client
decides what the server charges. Here the song length comes from the provider, and the manual
length is a fallback checked by a rule.

## See also

- Models and relations: [DATABASE.md](DATABASE.md)
- Routes and forms: [API.md](API.md)
- Access, data retention, secrets: [SECURITY.md](SECURITY.md)
- How Claude works in this repo: [AI-WORKFLOW.md](AI-WORKFLOW.md)
