# Layers and Python (pykaraoke)

*Where code belongs, and how to write it. Part of the `django-mtv` skill.*

Where code goes first, then the Python conventions the Ruff config enforces. The core Django
patterns are in `SKILL.md`. Folders and names are in `docs/ARCHITECTURE.md`, "Naming and placement".

## Ports and adapters

```mermaid
flowchart LR
  V[view] --> C[composition/] --> U[use case]
  U --> P[port]
  A[adapter] -.implements.-> P
  U --> D[domain]
```

### A use case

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

Rules:
- Ports come in through `__init__`, one command or query goes into `execute`.
- Its command or query has its own file. Output dataclasses stay with the use case.
- Takes and returns domain objects or its own small dataclasses, never `request` or a serializer.
- Raises `KaraokeError` subclasses. Never returns `None` or `False` to mean failure.
- Adapters are picked and transactions set in `composition/`, so the use case imports no Django.
- A shared step is its own use case with one `execute`, built by the use cases that need it.

### Entity invariants

What is always true of one object goes in its `__post_init__`; see "Where a rule goes" in
`docs/ARCHITECTURE.md`. Do not repeat the check in a use case.

### Keep it simple

- No base `UseCase` class, no abstract class for inbound ports, no DI library.
- A port exists for something outside the core: storage, network, hashing, tokens.
- Rule of three for helpers: extract on the third repetition.

---

## Python standards (pykaraoke)

Python 3.13+. Ruff is the only linter/formatter. No Black, no Flake8, no isort.

### Non-negotiables

1. **Type hints on every function signature.** Never `Any`. Use `X | None`, not `Optional[X]`.
2. **Early return over nesting.** Max 2 levels of indentation inside a function body.
3. **No bare `except:`** and no `except Exception` without re-raising or logging.
4. **f-strings** for interpolation. Never `%` or `.format()`.
5. **No mutable default arguments.** Ruff `B006` catches it.

### Shape of a function

```python
def get_event_title(event_id: int) -> str:
    event = KaraokeEvent.objects.filter(pk=event_id).first()
    if event is None:
        raise KaraokeError(f"Event {event_id} does not exist.")

    return event.title
```

Read it top to bottom: guard clauses first, happy path last, one return type.

### Naming

| Thing    | Convention               | Example                |
|----------|--------------------------|------------------------|
| Module   | `snake_case`, suffix     | `song_entity.py`       |
| Class    | `PascalCase`             | `SongRequest`          |
| Function | `snake_case`, verb first | `cancel_reservation`   |
| Boolean  | `is_` / `has_` / `can_`  | `is_open`, `has_seat`  |
| Constant | `UPPER_SNAKE`            | `MAX_SONGS_PER_PERSON` |
| Private  | leading `_`              | `_build_token`         |

Never abbreviate: `participation`, not `part`. Never `data`, `info`, `obj`, `tmp` as a name.

### Errors

Domain failures get their own exception class in `domain/<context>/exceptions/`:

```python
class KaraokeError(Exception):
    """Base for every domain failure in this app."""


class EventClosedError(KaraokeError):
    def __init__(self, event_id: int) -> None:
        super().__init__(f"Event {event_id} is closed for sign-ups.")
        self.event_id = event_id
```

Views catch `KaraokeError` and turn it into a message + redirect. Services raise, never
return `None` to signal failure. Never `return False` as an error channel.

### Ruff rule families enabled, and why

| Code     | Family                 | Why it's on                                                       |
|----------|------------------------|-------------------------------------------------------------------|
| `E`, `F` | pycodestyle / Pyflakes | Baseline correctness: undefined names, unused imports             |
| `I`      | isort                  | Import ordering, replaces the isort tool                          |
| `UP`     | pyupgrade              | Keeps syntax modern for the target Python                         |
| `B`      | bugbear                | Mutable defaults, loop-variable capture, silent `except`          |
| `S`      | bandit-in-ruff         | Catches `assert` in prod code, weak hashes, hardcoded secrets     |
| `DJ`     | flake8-django          | `null=True` on `CharField`, missing `__str__`, `Model.Meta` order |
| `C4`     | comprehensions         | `list(x for ...)` → `[x for ...]`                                 |
| `SIM`    | simplify               | Collapses redundant `if`/`else`, nested `with`                    |

Per-file ignores: `tests/**` drops `S101` (asserts are the point) and `**/migrations/**` is
excluded entirely (generated code).

### When Ruff and readability disagree

Ruff wins on style. If a rule is genuinely wrong for a line, add a scoped
`# noqa: <CODE>  # reason` on that line. Never a file-level or blanket `# noqa`. A `noqa`
without a reason comment is a review blocker.

### Docstrings and comments

One-line docstring on anything non-obvious: every service function, every model method, every
custom manager. Skip them on views whose name and template already say everything. Explain
**why**, not what the code already shows. Comments follow the same rule: rare, one line, only
when the *why* is not visible in the code (see `docs-writing`, "Sentences").
