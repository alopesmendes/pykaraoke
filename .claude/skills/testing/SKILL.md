---
name: testing
description: Test conventions for pykaraoke. Fakes for use cases, pytest-django for adapters, builders, what is worth testing per layer, and coverage rules. Use when writing or reviewing a test, when a test is flaky or slow, when deciding what to cover for a new feature, or when asked "do I need a test for this?".
---

# Testing (pykaraoke)

`pytest` + `pytest-django`. No `unittest.TestCase`, no `django.test.TestCase` subclassing. Plain
functions and fixtures.

## Layout

```
tests/
  test_architecture.py  # the import boundaries of docs/ARCHITECTURE.md
  application/conftest.py  # one fixture per fake port: `events`, `songs`, `bans`...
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

## Setup

- **Application tests** take the fake ports as fixtures (`events`, `participations`, `songs`...)
  and build the use case under test by hand. No database, no Django.
- **Builders** in `tests/fakes/builders/` (`add_event`, `join_event`, `PASSWORD`, `START`) hold the
  setup shared by several files. Add one when a third test needs the same lines.
- **Adapter and API tests** go through the real repositories (`EventRepositoryImpl().add(...)`) or
  the API (`sign_up(client, "marie")` in the API test files). Never `Model.objects.create(...)` in
  a test for something a repository already does.

## Database access

`@pytest.mark.django_db` on anything touching the ORM, or `pytestmark = pytest.mark.django_db` for
a module. Without it the test fails loudly. That is intentional: `tests/domain/` and
`tests/application/` need no database, and the marker keeps them honest.

Lock the query count of anything that lists:

```python
def test_roster_reads_a_fixed_number_of_queries(django_assert_max_num_queries):
    ...
    with django_assert_max_num_queries(3):
        ParticipationRepositoryImpl().list_for_event(event.id)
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

The floor is `fail_under = 70` in `[tool.coverage.report]` in `pyproject.toml`, measured on
`domain`, `application`, `adapters` and `pykaraoke` (`[tool.coverage.run] source`). A new top-level
source folder must be added there, or it is not measured. CI runs `pytest --cov` in the TEST job of
`ci.yml`; locally, `make cov`. Coverage is a floor, not a target. A green 70% with the use cases
untested is a failing test suite. `htmlcov/` is gitignored; open it when a
number looks wrong.

## Speed

- No `time.sleep`. Freeze time with a fixture if a test depends on it.
- No real network. The song metadata gateway has a fake for use cases and is stubbed in adapter
  tests. No real email: pytest-django swaps in the locmem backend, so assert on `mail.outbox`.
- `pytest -x -q` while iterating; the full run happens in CI.

## Before you say a feature is done

1. `make test` green.
2. A test exists that fails if the feature is reverted.
3. Every domain exception has a test that triggers it.
4. `docs/learning/` checklist updated. See skill `learning-checklist`.
5. A new layer rule or folder is covered by `tests/test_architecture.py`.

## See also

- Function shape, error classes, where the rule under test should live: skill `django-backend`
- Did it actually pass, and what is still uncovered: agent `verifier`
