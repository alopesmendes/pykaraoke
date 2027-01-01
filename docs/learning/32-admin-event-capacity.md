# 32: Admin changes an event's capacity

*What to learn from changing a capacity in place. Milestone 3.*

**Shipped:** an admin can PATCH `capacity` on an existing event. Lowering below the seats taken is
refused with 409; raising after the deadline gives the new seats to the waiting list.
**Files:** `domain/karaoke/rules/event_rules.py`, `application/karaoke/use_cases/events/update_event_capacity_use_case.py`,
`adapters/outbound/db/karaoke/repositories/event_repository_impl.py`, `adapters/inbound/api/karaoke/views/event_views.py`,
`frontend/admin/roster.html`, `frontend/js/pages/admin-roster.js`

---

## Concepts

- **Entity invariant vs rule**: `Event.__post_init__` checks "capacity is at least 1" because it is
  always true. `check_new_event_capacity` checks "at most 20" because old events may exceed it.
  `dataclasses.replace()` runs `__post_init__` again, so the use case gets the minimum for free.
- **Abstract port method**: adding `update_capacity` to `EventRepository` (an `ABC`) makes every
  class that forgets it fail to instantiate. The fake repository had to implement it too.
- **`QuerySet.update()` vs `save()`**: `update(capacity=…)` writes one column in one `UPDATE` and skips
  `save()` and signals. Saving the whole entity would rewrite every field from a possibly stale read.
- **Row lock + atomic block**: `lock()` runs `select_for_update()` inside `@transaction.atomic`, so two
  admins (or a sign-up) cannot read the same seat count and both pass the check.
- **Two layers for one rule**: DRF's `IntegerField(min_value, max_value)` answers 400 at the edge;
  the domain re-checks, so a caller that skips the serializer still cannot break the limit.

## Docs to read

- [ ] [QuerySet.update()](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#update). Why it
  bypasses `save()`, and what it returns (rows matched).
- [ ] [select_for_update()](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#select-for-update).
  Why it needs a transaction, and why SQLite ignores it.
- [ ] [Python `abc`](https://docs.python.org/3/library/abc.html). What happens when a subclass misses an
  abstract method.
- [ ] [dataclasses.replace](https://docs.python.org/3/library/dataclasses.html#dataclasses.replace).
  Why `__post_init__` runs again.

## Hands-on

Do these without Claude.

- [ ] Delete `update_capacity` from `EventRepositoryImpl` and run `uv run pytest tests/adapters -q`.
  Read the `TypeError` and say which class it names and why.
- [ ] PATCH `capacity: 0` and `capacity: 21`. For each, say whether the serializer or the domain
  refuses it (check the response and the code path).
- [ ] Remove the `if command.now >= updated.signup_deadline:` guard and run the use case tests. Name the
  test that fails and explain why.
- [ ] Wrap a call to `update_event_capacity` in `CaptureQueriesContext` and list the SQL it runs.

## Quiz

1. Why does `UpdateEventCapacityUseCase` call `replace(event, capacity=…)` before saving?
   <details><summary>Answer</summary>`replace` builds a new frozen `Event` and re-runs `__post_init__`, so a capacity below 1 raises `InvalidEvent` before anything is written.</details>
2. What does `EventModel.objects.filter(id=x).update(capacity=8)` skip compared with `save()`?
   <details><summary>Answer</summary>It skips `save()` and its signals, and writes only the named column.</details>
3. Why is the seat check done after `lock()` and not before?
   <details><summary>Answer</summary>Without the lock, another sign-up could add a seat between the count and the write, so the check would use a stale count.</details>
4. A signed-in non-admin calls the admin PATCH. Which status, and which class decides it?
   <details><summary>Answer</summary>401, from `AdminJWTAuthentication`, which refuses a valid token that is not an admin token ("Admin role required."). An anonymous visitor gets 404 from `IsAdminOr404`.</details>
5. Why does raising capacity before the deadline not promote anyone?
   <details><summary>Answer</summary>Before the deadline everyone is `WAITING`, and `PlaceDueEventsUseCase` places them by priority at the deadline, using the new capacity.</details>

## Gotchas hit

- **Code written before its tests** → I wrote the use case and view before the test files, against the
  launch order → wrote the tests afterwards and they passed. Next time, red first.
- **A test line that could not work** → `waiting.__class__() if False else waiting` → `join_event`
  returns `(who, participation)`, so `waiting` is already the id. Fix: `participations.get(event.id, waiting)`.
- **Response schema mismatch** → the PATCH was documented as `AdminEventSerializer`, but
  `to_event_response` has no `seats_taken`/`is_closed` → documented as `EventSerializer`.
- **Generic 409 text** → a 409 from the API shows the generic conflict text → the roster page
  checks `err.status === 409` and shows `admin.capacityBelowSeats` with the seats taken.

## Still unclear

- Why `select_for_update` is a no-op on SQLite, and how the test database handles the lock.
- The `@transaction.atomic` on composition functions versus a view-level `ATOMIC_REQUESTS` setting.
