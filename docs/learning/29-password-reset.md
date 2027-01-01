# 29: Password reset: a one-time link after the admin says yes

*What to learn from #59. Milestone 2.*

**Shipped:** a person asks with a pseudo and an email. The admin sees the request and accepts or
refuses it. Accept emails a link that works once for 30 minutes, and confirm sets the new password
and ends every session.
**Files:** `domain/karaoke/rules/password_reset_rules.py`, `application/karaoke/use_cases/accounts/`
(the five `*_password_reset_use_case.py` files), `pykaraoke/composition/password_reset_composition.py`,
`adapters/outbound/db/karaoke/models/password_reset_*_model.py`, `adapters/inbound/api/karaoke/views/password_reset_views.py`,
`frontend/js/pages/reset-password.js`

---

## Concepts

- **Hashed one-time token**: `secrets.token_urlsafe(32)` makes the secret; only its SHA-256 is
  stored. A database leak then gives no usable link. SHA-256 is fine here because the token is long
  and random. A password hasher is for short, guessable secrets, so it would only slow the lookup.
- **URL fragment**: everything after `#` stays in the browser. The reset page reads it, then
  `history.replaceState` removes it. `<meta name="referrer" content="no-referrer">` stops it leaking
  in a `Referer` header. A query string would reach server logs.
- **Row lock for a per-account counter**: `participants.lock(id)` then a re-read makes two requests
  at once count in turn. `select_for_update` holds the lock only inside `transaction.atomic()`, which
  is why the composition wraps the request. SQLite ignores the lock.
- **Send before save (accept)**: the link is emailed first, then the token is saved and the request
  deleted. If the send fails, no live link exists and the request stays, so the admin retries. The
  reverse order would leave a working link that nobody received.
- **Atomic confirm**: the password, the session revocation and the token deletion run in one
  `transaction.atomic()`. A crash midway leaves the old password and the link still usable.

## Docs to read

- [ ] [Django: Transactions](https://docs.djangoproject.com/en/6.1/topics/db/transactions/). Why
  `atomic()` wraps confirm and the request.
- [ ] [Django: `select_for_update()`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#select-for-update).
  Which databases honour it, and what happens outside a transaction.
- [ ] [Python: `secrets`](https://docs.python.org/3/library/secrets.html). Why not `random`.
- [ ] [Python: `contextlib.suppress`](https://docs.python.org/3/library/contextlib.html#contextlib.suppress).
  Used for the malformed-email 202.

## Hands-on

Do these in this repo, without Claude.

- [ ] Run `make dev` with the frontend on port 5500. Ask for a reset, accept it as admin, and read
  the link the console printed. Confirm it once, then try it again and read the 400.
- [ ] Open `password_reset_rules.py` and change `RESET_WAIT` to 5 seconds. Run
  `uv run pytest tests/application -q`. Say which test breaks and why.
- [ ] Set `FRONTEND_ORIGIN` blank, then accept a request. Read the 503 `reset_unavailable` and
  confirm the request is still in the admin list.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why store `SHA-256(token)` and not the token?
   <details><summary>Answer</summary>A leaked table then holds no usable link. The lookup hashes the
   token the person sends and matches the stored hash.</details>
2. Why is the token after `#` rather than in `?token=`?
   <details><summary>Answer</summary>Browsers do not send the fragment to the server, so it stays out
   of server logs and of the Referer header.</details>
3. Why does the request use case run inside `transaction.atomic()`?
   <details><summary>Answer</summary>`select_for_update` holds its lock only for the length of a
   transaction. Outside one, the lock is released straight away and two requests can race.</details>
4. Accept sends the email before saving the token. What happens if Brevo fails?
   <details><summary>Answer</summary>The exception stops the use case before the token is saved. The
   request stays pending and the admin can accept again. No live link exists.</details>
5. Why does the counter live on `ParticipantModel` and not on the request?
   <details><summary>Answer</summary>Accept and refuse delete the request. A counter stored there
   would reset each time the admin decides.</details>
6. An unknown pseudo gets 202, the same as a real one. Why?
   <details><summary>Answer</summary>So the answer does not reveal which accounts exist. This is
   user enumeration, and the 202 hides it.</details>

## Gotchas hit

- **Imports vanished on save** → the ruff hook's `--fix` removes imports that nothing uses yet →
  add the import in the same edit as its first use, or write the whole file in one go.
- **Commit blocked by E501** → a migration comment and a docstring were over 100 characters → shorten
  the lines. Ruff's limit is 100.
- **Malformed email returned 400** → the spec says 202 in every case → the view suppresses
  `InvalidEmail` and saves nothing.
- **Accept test failed on a second accept** → the test assumed the first accept left the request in
  place. It deletes it → create a new request after `RESET_WAIT`.
- **A setting held a full page URL** → both deployments run production settings, so one host
  cannot be right for both → `FRONTEND_ORIGIN` holds the origin and the server adds the path.

## Still unclear

- Why `select_for_update` needs Postgres to prove anything. No test runs two requests at once, so
  the lock is unproven until someone does.
- Why the window is fixed (opened by the first request) and not sliding. The rule was chosen, not
  derived.
- How `OneToOneField` with `CASCADE` removes a pending request when a participant is deleted.
