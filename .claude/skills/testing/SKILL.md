---
name: testing
description: Test conventions for pykaraoke. Pytest-django, fixtures vs factory-boy, what is worth testing in an MTV app, and coverage rules. Use when writing or reviewing a test, when a test is flaky or slow, when deciding what to cover for a new feature, or when asked "do I need a test for this?".
---

# Testing (pykaraoke)

`pytest` + `pytest-django` + `factory-boy`. No `unittest.TestCase`, no `django.test.TestCase`
subclassing. Plain functions and fixtures.

## Layout

```
tests/
  conftest.py        # shared fixtures
  factories.py       # factory-boy factories
  fakes/             # fake_<port>.py under repositories/, gateways/, security/; builders/
  domain/            # no database
  application/       # no database: use cases run against fakes
  adapters/          # inbound/api/ and outbound/db|security|external/
```

The folders mirror the source. `test_<source file name>.py`, so `add_song_use_case.py` is tested
by `test_add_song_use_case.py`. API tests cover a flow across views and are named for it
(`test_bans_api.py`). Every test folder has an `__init__.py`.

## Naming

`test_<what happens>[_when_<condition>]`, readable as a sentence:

```python
def test_sign_up_is_refused_when_the_event_is_closed(): ...
def test_banning_the_same_scope_twice_is_refused(): ...
def test_non_admin_gets_404_on_admin_routes(): ...
```

The name is the spec. If you cannot name it this way, you do not know what you are testing.

## Fakes

A fake is a working in-memory implementation of a port, one class per file, and it subclasses the
port. A new port method needs the fake and the real adapter. Prefer a fake to a mock. Shared setup
functions go in `tests/fakes/builders/`, not copied between test files.

## Fixtures vs factories

- **factory-boy** builds model instances. One factory per model in `tests/factories.py`,
  `Sequence` for unique fields, `SubFactory` for FKs, traits for variants.
- **pytest fixtures** wire the scenario (a client, a logged-in participant, a full event).
- Never call `Model.objects.create(...)` directly in a test. Go through the factory, so adding a
  required field breaks one file instead of forty.

```python
class ParticipantFactory(DjangoModelFactory):
    class Meta:
        model = Participant

    event = factory.SubFactory(KaraokeEventFactory)
    pseudo = factory.Sequence(lambda n: f"singer{n}")
    status = Participant.Status.CONFIRMED
```

## Database access

`@pytest.mark.django_db` on anything touching the ORM. Without it the test fails loudly. That is
intentional, it keeps pure-logic tests fast.

Use `django_assert_num_queries` to lock in query counts on overview pages:

```python
def test_overview_does_not_n_plus_one(client, django_assert_num_queries, event):
    ParticipantFactory.create_batch(20, event=event)
    with django_assert_num_queries(3):
        client.get(reverse("karaoke:overview", args=[event.access_token]))
```

## What to test, per layer

| Layer            | Test                                             | Skip                          |
|------------------|--------------------------------------------------|-------------------------------|
| Domain           | every rule, every boundary                       | plain dataclass fields        |
| Use case         | every refusal and every raised domain exception  | the adapters behind the ports |
| Outbound adapter | mapping, constraints, query counts               | Django's own behaviour        |
| API              | status code, body, access gating                 | rules already tested above    |

Do not test Django. Test **your** rules.

## Coverage

The floor is `fail_under = 70` in `[tool.coverage.report]` in `pyproject.toml`. CI runs
`pytest --cov` in the TEST job of `ci.yml`; locally, `make cov`. Coverage is a floor, not a target. A green 70%
with the use cases untested is a failing test suite. `htmlcov/` is gitignored; open it when a
number looks wrong.

## Speed

- No `time.sleep`. Freeze time with a fixture if a test depends on it.
- No real network, no real email. `EMAIL_BACKEND` is the locmem backend under test, then assert
  on `mail.outbox`.
- `pytest -x -q` while iterating; the full run happens in CI.

## Before you say a feature is done

1. `make test` green.
2. A test exists that fails if the feature is reverted.
3. Every domain exception has a test that triggers it.
4. `docs/learning/` checklist updated. See skill `learning-checklist`.

## See also

- Function shape and error classes: skill `django-mtv`, `layers-and-python.md`
- Where the rule under test should live: skill `django-mtv`, `layers-and-python.md`
- Deeper coverage audits: agent `eval-harness`
