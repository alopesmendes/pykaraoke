---
name: django-mtv
description: Django 6.1 MTV patterns and Python style for pykaraoke. Models, QuerySets, migrations, forms, views, templates, URL naming, N+1 queries, type hints, naming, exceptions and Ruff. Also decides where logic belongs (domain, use case, model, serializer, view) and how files and classes are named. Use when creating or changing a model, writing a migration, building a form, adding a view or URL, editing a template, fixing an N+1, writing or reviewing a .py file, adding business logic, or asked "where should this go?".
---

# Django MTV and Python (pykaraoke)

Django 6.1, PostgreSQL 17. Hexagonal layout: `docs/ARCHITECTURE.md` has the folders and the naming
table, `docs/DATABASE.md` the models. The code samples below show Django features; they are not
copies of this project's models.

Layer decisions, Python style and the Ruff rules are in `layers-and-python.md`, next to this file.
Read it when deciding where code goes or how to write a function.

## Where logic goes

| The logic is... | It belongs in |
|---|---|
| A rule about values | `domain/karaoke/rules/` |
| A rule needing stored data, or a state change | a use case in `application/karaoke/use_cases/` |
| A reusable query | a repository method |
| A database invariant | `Meta.constraints` |
| Shape of user input | serializer |
| HTTP: status, error message | view |

Fast test: could this rule be true in a CLI command with no browser? If yes, domain or use case.

The code below is the pattern to follow. The models are **planned, not written** until Milestone 2:
check `docs/DATABASE.md` before copying a field.

## Models

```python
class Participant(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", _("Confirmed")
        WAITING = "waiting", _("Waiting list")
        CANCELLED = "cancelled", _("Cancelled")

    event = models.ForeignKey(
        "karaoke.KaraokeEvent", on_delete=models.CASCADE, related_name="participants"
    )
    pseudo = models.CharField(max_length=40)
    status = models.CharField(max_length=16, choices=Status, default=Status.WAITING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["event", "pseudo"], name="unique_pseudo_per_event"),
        ]
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.pseudo} @ {self.event}"
```

Rules:
- **Never `null=True` on a text field.** Use `blank=True` + `default=""`. Ruff `DJ001` enforces it.
- **Always name your `related_name`.** `participants`, not `participant_set`.
- **Always `__str__`.** The admin overview page depends on it.
- Enforce invariants in the database with `UniqueConstraint` / `CheckConstraint`, not only in forms.
- `TextChoices` for every status field. Never free-form strings.

## QuerySets and N+1

Query logic goes on a custom manager/QuerySet, never inline in a view:

```python
class ParticipantQuerySet(models.QuerySet):
    def confirmed(self) -> "ParticipantQuerySet":
        return self.filter(status=Participant.Status.CONFIRMED)

    def for_overview(self) -> "ParticipantQuerySet":
        return self.select_related("event").prefetch_related("song_requests")
```

- `select_related` for forward FK / one-to-one. `prefetch_related` for reverse FK / M2M.
- Django 6.1 adds **fetch modes**: `.fetch_mode(models.FETCH_PEERS)` makes an unfetched field
  access load that field for every instance from the same queryset in one query. Good safety net
  for templates, **not** a replacement for `select_related`. Reach for it when a template
  touches a field you did not plan for.
- Lock the query count in a test with `django_assert_num_queries` (see `testing`). An overview
  page must be O(1) queries, not O(n). There is no debug toolbar in this project.

## Migrations

- One migration per logical change; run `python manage.py makemigrations` and **read the file**
  before committing.
- Never edit an applied migration. Add a new one.
- Data migrations get `RunPython(forward, reverse)`. Always supply the reverse.
- `python manage.py makemigrations --check --dry-run` runs in CI: a model change without a
  migration fails the build.

## API: serializers, views, URLs

- A serializer checks the shape of input. Business rules stay in the domain or a use case.
- A view parses with a serializer, calls one `composition/` function with a command or query, maps
  the result with `<resource>_mapper.py`, and turns domain exceptions into a status code.
- Never trust the body for identity: the caller comes from the token, the event from the URL.
- Every user-facing string is wrapped in `gettext_lazy as _` (FR is the default locale).
- Route names are `karaoke-<thing>` in `adapters/inbound/api/karaoke/urls.py`. Routes are
  specified in `docs/API.md`; update it in the same change.

## See also

- Layer boundaries, Python conventions, Ruff: `layers-and-python.md` (this skill)
- Testing models, forms, views: skill `testing`
- Docstrings and comments: `docs-writing`, section "Sentences"
