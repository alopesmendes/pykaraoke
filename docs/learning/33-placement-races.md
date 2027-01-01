# 33: Placement races: lock first, read again, one lock order

*What to learn from issue #85. Milestone 3.*

**Shipped:** placement, override and ban take the event lock before they read the capacity or write a
participation, and the waiting-list run re-reads the event after the lock.
**Files:** `application/karaoke/use_cases/events/place_waiting_use_case.py`,
`override_placement_use_case.py`, `ban_participant_use_case.py`,
`tests/application/karaoke/events/test_place_waiting_use_case.py`,
`tests/adapters/outbound/db/karaoke/test_placement_races_postgres.py`

---

## Concepts

- **Check-then-act race**: a value read, then acted on, can change in between. The capacity read
  before `lock()` is stale by the time the seats are counted. Fix: read after the lock.
- **Stale object passed in**: `PlaceWaitingCommand` carries an `Event` read earlier. Its `capacity`
  is a copy, not the row. `GetEventUseCase` after `lock()` gives the row as it is now.
- **Lost update**: the raise reads a participation as `waiting`, then writes `accepted` with the whole
  row. An admin's `refused` committed in between is overwritten. A full-row `update()` does not merge.
- **Lock order**: every path takes the event lock before participation rows. Two transactions that
  lock in the same order cannot deadlock each other. Ban used to write rows first, then lock.
- **Postgres READ COMMITTED**: each statement sees rows committed before it started, and a row lock
  lasts until the transaction ends. A second writer waits on `select_for_update`, then reads fresh data.

## Docs to read

- [ ] [Django: `select_for_update`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#select-for-update).
  Why the lock needs `atomic()`, and what `list(...)` forces.
- [ ] [Django: transactions](https://docs.djangoproject.com/en/6.1/topics/db/transactions/). One
  connection per thread, and what a thread sees when another commits.
- [ ] [PostgreSQL: read committed](https://www.postgresql.org/docs/18/transaction-iso.html#XACT-READ-COMMITTED).
  Why a write can wait and then see the committed value.
- [ ] [Python: `threading.Thread.join`](https://docs.python.org/3/library/threading.html#threading.Thread.join).
  The timeout returns even when the thread is still running.

## Hands-on

Do these in this repo, without Claude.

- [ ] Remove the `self._events.lock(...)` line in `override_placement_use_case.py` and run
  `uv run pytest tests/application/karaoke/events/test_override_placement_use_case.py`. Read which
  assertion fails and why.
- [ ] Swap the two lines in `place_waiting_use_case.py` (re-read before `lock()`). Rerun the
  `rechecks_capacity` test and explain why it still passes or fails.
- [ ] Run the Postgres race test with a `DATABASE_URL` that points at a real Postgres you own
  (see `docs/SETUP.md`). Explain what it proves that the SQLite tests cannot.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why is re-reading the event after `lock()` needed, when the caller already passed an `Event`?
   <details><summary>Answer</summary>The passed object is a copy from before the lock. An admin can
   lower the capacity in between, so the seat check must read the row the lock now protects.</details>
2. Ban and the capacity raise both touch the same event. Why does a fixed lock order prevent a deadlock?
   <details><summary>Answer</summary>Both take the event lock before any participation row. A
   transaction waiting on the event lock holds no row, so the other cannot wait on it in reverse.</details>
3. Why is a test that checks "locks before reading" weak unless the spy clears its history after setup?
   <details><summary>Answer</summary>Setup sign-ups already lock and read the event, so the spy records
   them. The assertion then passes with no fix at all. Clear the lock and read lists after setup.</details>
4. In the Postgres race test, why does the worker thread call `connection.close()`?
   <details><summary>Answer</summary>Django keeps one connection per thread. A worker that is not
   closed leaves its connection open after the test, so it is not returned to the pool.</details>

## Gotchas hit

- **A lock-order test that passed before the fix** → the setup's sign-up had already filled the
  `locked` list and the reads list → clear both after setup, then confirm the test fails first.
- **The Postgres test skipped silently** → `pyproject.toml` blanks `DATABASE_URL` through pytest-env,
  so a shell variable does not reach the test run → the test can only run against Postgres through a
  settings module outside the repo. The local role was missing, so it has not run yet.
- **A global ban now locks closed events too** → the lock is taken before the event is read, so the
  "is it closed" check runs under a lock it does not need. Harmless, but worth knowing.

## Still unclear

- Deadlock detection: Postgres aborts one side, and the API answers 503. Why a global ban, locking
  events one by one in the order of its rows, still can deadlock with another ban that has the rows in
  a different order.
- How `threading` and pytest-django's `transaction=True` share data between connections.
