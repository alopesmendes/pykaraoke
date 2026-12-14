# 14: Karaoke participation

*What to learn from events, placement and the admin roster. Milestone 2.*

**Shipped:** admins create karaoke nights with a deadline, participants sign up with guests and see
their placement, admins see the roster and each person's history. The deadline run is a command.
**Files:** `domain/karaoke/rules.py`, `application/karaoke/services.py`,
`infrastructure/db/karaoke/repositories.py`, `infrastructure/db/karaoke/management/commands/`,
`interface/api/karaoke/views.py`, `interface/api/karaoke/authentication.py`

---

## Concepts

- **Read-then-write race and row locks**: two sign-ups can both read "one seat left" and both take
  it. `select_for_update()` inside `transaction.atomic()` makes the second reader wait until the
  first commits. The lock is in `repositories.py` (`lock`), called first in `sign_up_to_event`.
- **Ports and adapters**: `EventRepository` is an ABC in `application/`. Services take it as an
  argument, so their tests use a fake and need no database. `composition.py` wires the real one.
- **DRF runs authentication before permissions**: `APIView.initial()` authenticates first, so an
  exception from a bad token is answered before `IsAdminOr404` runs. This is why the admin routes
  needed their own authentication class to answer 404.
- **Batch reads instead of N+1**: the roster loads participations once, then all names in one
  `filter(id__in=...)`. The query count stays at 3 whatever the number of participants.
- **Naive vs aware datetimes**: comparing the two raises `TypeError`. Domain tests use naive
  datetimes and the services use aware ones, so a mix-up only shows when the two meet.

## Docs to read

- [ ] [Django: `select_for_update`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#select-for-update).
  Why it must run inside a transaction, and why SQLite ignores it.
- [ ] [Django: transactions](https://docs.djangoproject.com/en/6.1/topics/db/transactions/#controlling-transactions-explicitly).
  `atomic()` as a decorator and as a context manager, and savepoints.
- [ ] [Django: `CheckConstraint`](https://docs.djangoproject.com/en/6.1/ref/models/constraints/#checkconstraint).
  Why `capacity >= 1` lives in the database as well as in `check_event_schedule`.
- [ ] [DRF: authentication](https://www.django-rest-framework.org/api-guide/authentication/#custom-authentication).
  What a custom `authenticate()` may raise, and what the client sees.
- [ ] [DRF: permissions](https://www.django-rest-framework.org/api-guide/permissions/). When
  `check_permissions` runs, relative to authentication.
- [ ] [Django: custom management commands](https://docs.djangoproject.com/en/6.1/howto/custom-management-commands/).
  `add_arguments`, `handle`, and `CommandError`.

## Hands-on

Do these in this repo, without Claude.

- [ ] Change `is_closed` in `domain/karaoke/rules.py` from `>=` to `>`. Run
  `uv run pytest tests/domain -q` and read which test fails. Put it back.
- [ ] Delete the `events.lock(event_id)` line in `sign_up_to_event`, then run
  `uv run pytest tests/application -q -k locks`. Explain why the test still tells you the lock is
  missing, and why no test here can show the race itself.
- [ ] Start the dev server and call `GET /api/admin/events/` with `Authorization: Bearer garbage`,
  then `GET /api/events/` with the same header. Explain the two status codes from the auth order.
- [ ] Write a test that the roster stays at 3 queries with 50 participants instead of 10.
- [ ] Run `uv run python manage.py place_due_events` on a database where one deadline has passed,
  and check the participation's `placement` in `manage.py shell`.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why does `sign_up_to_event` lock the event before it counts seats?
   <details><summary>Answer</summary>So no other transaction can change the seat count between
   the read and the write. Without the lock, two sign-ups can both see one free seat.</details>
2. A request has a bad token and hits an admin route. Which runs first, authentication or the
   permission check?
   <details><summary>Answer</summary>Authentication. Its exception is handled before
   `IsAdminOr404` runs, so the admin route must convert it to 404 itself.</details>
3. What happens if `select_for_update()` is evaluated outside a transaction on PostgreSQL?
   <details><summary>Answer</summary>Django raises `TransactionManagementError`, because the lock
   would be released at once.</details>
4. Why is the roster 3 queries whatever the number of participants?
   <details><summary>Answer</summary>One for the event, one for the participations, and one
   `filter(id__in=...)` for the names. Nothing is fetched per row.</details>
5. Why does `is_closed` live in `domain/karaoke/rules.py` and not in the view?
   <details><summary>Answer</summary>A business rule belongs in the domain, so it has one
   definition. The view only renders what the service returns.</details>

## Gotchas hit

- **Bad token on an admin route answered 401, not 404** → DRF authenticates before it checks
  permissions, so `IsAdminOr404` never ran → `AdminJWTAuthentication` turns the failure into
  `Http404`.
- **Tests got 301 redirects** → `SECURE_SSL_REDIRECT` redirects plain HTTP → `SecureAPIClient`
  defaults to HTTPS.
- **Schema validation failed on two `jwtAuth` components** → the subclass reused the name with a
  different identity → renamed the admin scheme to `jwtAdminAuth`.
- **Command test never placed anyone** → the command reads the real clock, and the test used fixed
  2027 dates → use `timezone.now()` offsets in the test.
- **Duplicate sign-up raised a raw `IntegrityError`** → the repository did not translate it → catch
  it in `add` and raise `AlreadySignedUp`. Matching the constraint name is unreliable (SQLite's
  message does not contain it), so every `IntegrityError` on that insert is mapped.
- **Lint flagged `assert` in a service** → ruff S101 → replaced with an explicit `raise`.

## Still unclear

- What PostgreSQL does with `FOR UPDATE` under the default READ COMMITTED isolation level.
- How `atomic()` nests when the view, the composition root and the command all open one.
- Why the old repositories use `abstractclassmethod` while new ones use `abstractmethod`.
