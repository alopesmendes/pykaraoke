---
name: django-backend
description: Python style and Django adapter conventions for pykaraoke. Type hints, early returns, errors, naming, Ruff, ORM models, migrations, repositories and N+1, DRF serializers and views. Also answers "where should this go?". Use when writing or reviewing a .py file, changing a model or a migration, adding a use case, a view, a serializer or a route, or fixing a slow query.
---

# Django backend and Python (pykaraoke)

Django 6.1, DRF, PostgreSQL 18, hexagonal layout. The folders, the naming table and the
dependency rule are in `docs/ARCHITECTURE.md`, and the models in `docs/DATABASE.md`. This skill
holds what those do not: how to write the code.

## Where does it go?

Read "Where a rule goes" and "What goes where" in `docs/ARCHITECTURE.md`. The fast test: could
this rule be true in a command-line script with no browser? If yes, it is domain or use case.
`tests/test_architecture.py` fails when a layer imports what it must not.

## A use case

```python
# commands/events/unban_participant_command.py
@dataclass(frozen=True)
class UnbanParticipantCommand:
    participant_id: uuid.UUID
    event_id: uuid.UUID | None


# use_cases/events/unban_participant_use_case.py
class UnbanParticipantUseCase:
    def __init__(self, bans: BanRepository):
        self._bans = bans

    def execute(self, command: UnbanParticipantCommand) -> None:
        if not self._bans.remove(command.participant_id, command.event_id):
            raise BanNotFound(str(command.participant_id))
```

- Ports come in through `__init__`. One command or query goes into `execute`, own file each.
- Takes and returns domain objects or its own small dataclasses, never a request or a serializer.
- The clock comes in the command (`now`). A use case never reads it.
- Raises `KaraokeError` subclasses. Never returns `None` or `False` to mean failure.
- A step shared by several use cases is its own use case with one `execute`.
- No base `UseCase` class, no DI library, no port for something inside the core.

## Python

Python 3.13+. Ruff is the only linter and formatter (`E F I UP B S DJ C4 SIM`, see `pyproject.toml`).

1. **Type hints on every signature.** Never `Any`. `X | None`, not `Optional[X]`.
2. **Early return over nesting.** At most 2 levels of indentation in a function body.
3. **No bare `except`**, and no `except Exception` without re-raising or logging.
4. **f-strings**, never `%` or `.format()`. **No mutable default arguments.**
5. **`# noqa: CODE  # reason`** on the line, never file-wide. No reason, no merge.

Guard clauses first, happy path last, one return type (`GetOpenEventUseCase.execute`):

```python
def execute(self, query: GetOpenEventQuery) -> Event:
    event = self._get_event.execute(GetEventQuery(event_id=query.event_id))
    if is_closed(event, query.now):
        raise EventClosed(str(query.event_id))
    return event
```

| Thing | Convention | Example |
|---|---|---|
| Function | `snake_case`, verb first | `check_share_open` |
| Boolean | `is_` `has_` `can_` | `is_closed`, `has_room` |
| Constant | `UPPER_SNAKE` | `PASSWORD_MAX_LENGTH` |
| Private | leading `_` | `_placement` |

Never abbreviate (`participation`, not `part`). Never `data`, `info`, `obj`, `tmp` as a name.

Domain failures are one exception class each, in `domain/<context>/exceptions/`, deriving from
`KaraokeError`. The view maps them to a status in `refusal()` (`views/common_views.py`); a new
exception without an entry there answers 400 "Invalid request".

One-line docstring on anything non-obvious. Say why, not what. Comments are rare (`docs-writing`).

## Models and migrations (`adapters/outbound/db/`)

- A model maps, it does not decide. No business method on it.
- Never `null=True` on a text field: `blank=True` and `default=""`. Ruff `DJ001` enforces it.
- Name every `related_name`. Give every model a `__str__`.
- Rules that must hold for all rows go in `Meta.constraints` (`UniqueConstraint`,
  `CheckConstraint`). A repository turns the `IntegrityError` into a domain exception.
- Enum-like columns use `choices` whose values equal the domain `StrEnum` values.
- One migration per logical change. Read the generated file. Never edit an applied one.
  Data migrations get a `reverse`. CI runs `makemigrations --check`.

## Repositories and queries

- A repository returns entities through a mapper in `db/<context>/mappers/`. No `QuerySet` and
  no model instance leaves the adapter.
- A method that returns many rows runs one query: `filter(id__in=...)` (`get_many`), not a
  query per row. `select_related` for a forward FK, `prefetch_related` for a reverse FK or M2M.
- Row locks (`select_for_update`) need a transaction. `composition/` opens it with
  `transaction.atomic`; SQLite ignores the lock.
- Pin a query count with `django_assert_max_num_queries`, as
  `test_playlist_list_has_a_fixed_number_of_queries` does.

## HTTP (`adapters/inbound/api/`)

- A serializer checks the shape of the input: types, lengths, the database's own limits. A
  business limit lives in `domain/.../rules/` and the serializer imports its constant.
- A view parses with a serializer, builds a command or query, calls **one** `composition/`
  function, maps the result in `<resource>_mapper.py`, and turns `KaraokeError` into a status.
- Identity comes from the token, never from the body. The caller is `participant_id_of(request)`.
- Admin routes answer 404, not 403, to everyone else (`IsAdminOr404`).
- Every view has `extend_schema`, or it is missing from the OpenAPI file.
- User-facing strings use `gettext_lazy as _`. French is the default locale.
- A new or changed route updates `docs/API.md` in the same change.

## See also

- Tests: skill `testing`. Docstrings and comments: skill `docs-writing`, "Sentences".
- Review before a PR: agent `verifier`.
