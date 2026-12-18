# 14: Karaoke participation

> **Update (#47):** the code moved to ports and adapters. Paths and function names below are as they were then; see [18](18-hexagonal-layout.md) for where each thing lives now.

*What to learn from events, placement, bans and the admin roster. Milestone 2.*

**Shipped:** admins create and delete karaoke nights, and ban a participant globally or from one
night. Participants sign up with guests and see their placement. Admins see the roster and each
person's history. The deadline run is a command.
**Files:** `domain/karaoke/rules.py`, `application/karaoke/events.py`,
`infrastructure/db/karaoke/repositories.py`, `infrastructure/db/karaoke/models.py`,
`interface/api/karaoke/views/events.py`, `interface/api/karaoke/authentication.py`

---

## Concepts

- **Read-then-write race and row locks**: two sign-ups can both read "one seat left".
  `select_for_update()` inside `transaction.atomic()` makes the second wait. Called first in
  `sign_up_to_event`.
- **Ports and adapters**: `EventRepository` and `BanRepository` are ABCs in `application/`. Services
  take them as arguments, so tests use fakes and need no database.
- **DRF runs authentication before permissions**: a bad token is answered before `IsAdminOr404`
  runs. That is why admin routes need their own authentication class, to answer 404.
- **Access tokens cannot be revoked**: a banned person's token lasts 10 minutes, so the ban is
  checked on every request in `ParticipantJWTAuthentication`, not only at sign-in.
- **NULL in unique constraints**: a plain unique on `(participant, event)` lets two global bans
  (event NULL) coexist. Two conditional constraints fix it.
- **Batch reads instead of N+1**: the roster loads participations once, then all names in one
  `filter(id__in=...)`. Three queries whatever the number of participants.

## Docs to read

- [ ] [Django: `select_for_update`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#select-for-update).
  Why it needs a transaction, and why SQLite ignores it.
- [ ] [Django: transactions](https://docs.djangoproject.com/en/6.1/topics/db/transactions/#controlling-transactions-explicitly).
  `atomic()` as decorator and context manager, and savepoints.
- [ ] [Django: `UniqueConstraint` with `condition`](https://docs.djangoproject.com/en/6.1/ref/models/constraints/#uniqueconstraint).
  Why NULLs never clash in a plain unique index.
- [ ] [DRF: authentication](https://www.django-rest-framework.org/api-guide/authentication/#custom-authentication).
  What `authenticate()` may raise, and what the client sees.
- [ ] [DRF: permissions](https://www.django-rest-framework.org/api-guide/permissions/). When
  `check_permissions` runs, relative to authentication.
- [ ] [Django: custom management commands](https://docs.djangoproject.com/en/6.1/howto/custom-management-commands/).
  `add_arguments`, `handle`, and `CommandError`.

## Hands-on

Do these in this repo, without Claude.

- [ ] Change `is_closed` in `domain/karaoke/rules.py` from `>=` to `>`. Run
  `uv run pytest tests/domain -q`, read which test fails, then put it back.
- [ ] Remove the ban check in `ParticipantJWTAuthentication`, run
  `uv run pytest tests/interface/test_bans_api.py -k access_token -q`, and explain the failure.
- [ ] Start the dev server and call `GET /api/admin/events/` with `Authorization: Bearer garbage`,
  then `GET /api/events/` with the same header. Explain the two status codes from the auth order.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why does `sign_up_to_event` lock the event before it counts seats?
   <details><summary>Answer</summary>So no other transaction can change the seat count between
   the read and the write.</details>
2. A request has a bad token and hits an admin route. Which runs first, authentication or the
   permission check?
   <details><summary>Answer</summary>Authentication. Its exception is handled before
   `IsAdminOr404` runs, so the admin route must convert it to 404 itself.</details>
3. Why is the roster 3 queries whatever the number of participants?
   <details><summary>Answer</summary>One for the event, one for the participations, and one
   `filter(id__in=...)` for the names.</details>
4. Why does a plain `UniqueConstraint(fields=["participant", "event"])` not stop two global bans?
   <details><summary>Answer</summary>A NULL never equals another NULL in a unique index, so two rows
   with event NULL both pass. A conditional constraint on `event IS NULL` covers it.</details>
5. Why does `is_closed` live in `domain/karaoke/rules.py`, not in the view?
   <details><summary>Answer</summary>A business rule belongs in the domain, so it has one
   definition. The view only renders what the service returns.</details>

## Gotchas hit

- **Bad token on an admin route answered 401** → DRF authenticates before it checks permissions →
  `AdminJWTAuthentication` turns the failure into `Http404`.
- **Tests got 301 redirects** → `SECURE_SSL_REDIRECT` → `SecureAPIClient` defaults to HTTPS.
- **Schema validation failed on two `jwtAuth` components** → one name, two identities → the admin
  scheme is named `jwtAdminAuth`.
- **Command test never placed anyone** → the command reads the real clock, the test used fixed
  2027 dates → use `timezone.now()` offsets.
- **Duplicate sign-up raised a raw `IntegrityError`** → the repository did not translate it → catch
  it in `add` and raise `AlreadySignedUp`.
- **Ban test failed after removing one ban** → the global ban still covers the event → assert on the
  row count instead.
- **Event with a start before its deadline was refused (400)** → the deadline must come before the
  start → set it to the day before.

## Still unclear

- What PostgreSQL does with `FOR UPDATE` under READ COMMITTED.
- How `atomic()` nests when the view, the composition root and the command all open one.
- Why the old repositories use `abstractclassmethod` while new ones use `abstractmethod`.
