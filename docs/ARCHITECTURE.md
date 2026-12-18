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
  commands/  queries/                # one input per file, same feature folders
adapters/
  inbound/api/
    karaoke/               # urls, authentication, permissions
      views/  serializers/  responses/  mappers/      # one file per resource
    health/  ping/  docs/  guards.py
  outbound/
    db/karaoke/            # Django app: models/, mappers/, repositories/, ...
    security/              # password hasher, token issuer
    external/              # song metadata gateway
tests/                     # domain/, application/, adapters/ mirror the source; fakes/
frontend/                  # static pages, see FRONTEND.md
```

The Django app label is `karaoke`, whatever the folder path, so table names and migration history
do not depend on where the app lives.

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
| Its output, same file | | named after the thing: `EventRoster`, `Budget` |
| Adapter (implements a port) | `<port file>_impl.py`; the folder says which technology (`db/`, `security/`, `external/`) | `SongRepositoryImpl`, `SongMetadataGatewayImpl` |
| ORM model | `<name>_model.py` | `SongModel` |
| Row mapper | `db/<context>/mappers/<resource>_mapper.py` | `to_song_entity()` |
| Wiring | `composition/<feature>_composition.py`, `composition/adapter_factories.py` | `add_song()`, `song_repository()` |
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

## Why MTV and not a JSON API

The spec's non-goals are explicit: no multi-page SPA, no real authentication, no persistent user
data. Django's server-rendered MTV gives forms, CSRF, validation, messages and i18n for free.
Adding DRF plus a frontend framework would mean re-implementing all of it in JavaScript for a site
five people use on a Friday night.

Interactivity that needs it (the toaster, the cancel modal) is progressive enhancement on top of
working HTML forms. A user with no JavaScript can still sign up and cancel.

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
- **Built per call, not at import.** Nothing is wired before a test can replace it. The one
  exception is the song metadata gateway, cached because it keeps the Spotify token.
- **Views do not build use cases.** They would have to import outbound adapters, and each caller
  would repeat the wiring and the transaction.

Sources: [Mark Seemann, Composition Root](https://blog.ploeh.dk/2011/07/28/CompositionRoot/),
[Cosmic Python, chapter 13](https://www.cosmicpython.com/book/chapter_13_dependency_injection.html)
and [Django repositories and services](https://dev.to/soldatov-ss/django-without-the-mess-repositories-for-data-services-for-rules-k8e).

## Access model

There are no user accounts. Access is a single unguessable link per event.

```mermaid
flowchart TD
  A[Visitor opens link] --> B{Token valid?}
  B -->|no| N[404: do not leak that the event exists]
  B -->|yes| C{Seats left?}
  C -->|yes| D[Confirmed]
  C -->|no| E[Waiting list]
  D --> F[Session remembers this participant]
  E --> F
  F --> G[Can update or cancel own status]
```

The session is a convenience so a returning visitor sees their own row highlighted. It is not a
security boundary. Every state change re-checks the token server-side. Details in
[SECURITY.md](SECURITY.md).

## Internationalisation

Documentation, code and commits are in **English**. User-facing strings are **French by default**,
with Japanese as a secondary locale. That is the audience, per the spec.

Every visible string goes through `gettext_lazy` in Python and `{% translate %}` in templates from
the first commit that introduces it. Retro-fitting i18n after the fact means touching every
template again.

## Boundaries this project will not cross

- No OAuth. Passwords exist only for participant sign-in, stored as salted hashes.
- No SPA, no client-side router, no build step for JavaScript.
- No background worker queue. The one scheduled job (data purge) is a management command run by
  cron.
- No multi-tenancy. One group of friends, many events.

## See also

- Models and relations: [DATABASE.md](DATABASE.md)
- Routes and forms: [API.md](API.md)
- Access, data retention, secrets: [SECURITY.md](SECURITY.md)
- How Claude works in this repo: [AI-WORKFLOW.md](AI-WORKFLOW.md)
