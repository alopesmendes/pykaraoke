---
name: account-verification
description: Account verification: 6-digit code by email, or validation by an admin
branch: feat/56-account-verification--6-digit-code-by-email-or-sms
issue: 56
tools: Read, Glob, Grep, Bash, Edit, Write
model: claude-sonnet-5-5
effort: medium
memory: none
level: beginner
---

# 23: Account verification

*What to learn from the 6-digit code, its limits, the wall for unverified accounts and the blocking dialog. Milestone 3.*

**Shipped:** after sign-up a person types a code sent by email (Brevo) in a dialog Escape cannot close, or an admin validates the account. Until then every participant route answers 403.
**Files:** `domain/karaoke/rules/verification_rules.py`, `application/karaoke/use_cases/accounts/confirm_code_use_case.py`, `adapters/outbound/db/karaoke/repositories/verification_code_repository_impl.py`, `pykaraoke/composition/verification_composition.py`, `adapters/inbound/api/karaoke/permissions.py`, `frontend/js/pages/verify.js`

---

## Concepts

- **Count the try before comparing**: `count_try` is one `UPDATE ... WHERE failed_tries < 5` with `F("failed_tries") + 1`. The database lets only five callers through, however many arrive at once. Compare first and count after, and ten simultaneous guesses all pass the check.
- **No `@transaction.atomic` on `confirm_code`, on purpose**: the use case counts a wrong try, then raises to refuse. Inside a transaction the raise rolls the count back, so the limit of five would never be reached.
- **Save inside a transaction, send outside it**: `issue_code` commits the row, then calls Brevo. A slow provider holds no lock. A failed send leaves the row, because a timeout may have delivered the email and the limits count it.
- **`select_for_update` via `ParticipantRepository.lock`**: two requests at once could both pass "fewer than 4 codes". Locking the participant row makes the second wait. It does nothing on SQLite and has never run on Postgres.
- **A permission class that is closed by default**: `IsParticipant` extends `IsSignedIn` and raises `AccountUnverified` (403, `code: account_unverified`). A new route is closed unless someone names `IsSignedIn`.
- **A native `<dialog>` that Escape cannot close**: `showModal()`, a `cancel` handler with `preventDefault()`, and a `close` handler that reopens it, because some browsers close on a second Escape.

## Docs to read

- [ ] [`F()` expressions](https://docs.djangoproject.com/en/6.1/ref/models/expressions/#f-expressions). An update done in the database, not read then written.
- [ ] [`select_for_update`](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#select-for-update). What it locks, and when it does nothing.
- [ ] [Database transactions](https://docs.djangoproject.com/en/6.1/topics/db/transactions/#controlling-transactions-explicitly). What `atomic` rolls back when an exception leaves it.
- [ ] [DRF permissions](https://www.django-rest-framework.org/api-guide/permissions/#custom-permissions). `has_permission`, and raising an exception instead of returning `False`.
- [ ] [`secrets`](https://docs.python.org/3/library/secrets.html) and [`dataclasses.field(repr=False)`](https://docs.python.org/3/library/dataclasses.html#dataclasses.field). Why the code and the contact stay out of logs.
- [ ] [`<dialog>`: `showModal()` and the `cancel` event](https://developer.mozilla.org/en-US/docs/Web/HTML/Element/dialog). What Escape does by default.

## Hands-on

- [ ] Add `@transaction.atomic` above `confirm_code`, run `tests/adapters/inbound/api/test_verification_api.py`, read the failure, then remove it.
- [ ] Move the `count_try` call after the hash compare in `ConfirmCodeUseCase`. Which test fails, and why does it not prove the race?
- [ ] Make `make_admin` skip `ValidateAccountUseCase` in a test. Why is the first admin of a fresh site stuck?
- [ ] In `manage.py shell`, run `new_code()` ten times. Why `f"{n:06d}"` and not `str(n)`?
- [ ] Open `verify.html?preview=1`, send any address, press Escape four times, then delete the `cancel` handler in `verify.js` and press it again.
- [ ] Sign up in dev and find the code in the terminal. Then wait 10 minutes and confirm it: which answer comes back, and why the same one as a wrong code?

## Quiz

1. Why does a wrong, an expired and a missing code all answer `invalid_code`?
   <details><summary>Answer</summary>The answer must not say which one it was. Otherwise a caller could tell whether a live code exists. They are one `InvalidValidationCode(REFUSED)`.</details>
2. A person asks for a 4th code. How many re-sends are left after it?
   <details><summary>Answer</summary>0. `MAX_CODES` is 4: the first code and 3 re-sends. `resends_left(4)` is `max(4 - 4, 0)`.</details>
3. The send to Brevo times out. Is the code counted?
   <details><summary>Answer</summary>Yes. The row was committed first and stays. The API answers 503 `code_not_sent`, and the person may have received it.</details>
4. Why does `IsParticipant` raise `AccountUnverified` instead of returning `False`?
   <details><summary>Answer</summary>Returning `False` gives a plain 403 with no `code`. The exception carries `account_unverified`, which the frontend reads to go to `verify.html`.</details>
5. Where is the email address after the request ends?
   <details><summary>Answer</summary>Nowhere. It lives in the command (hidden from `repr`) and in the call to the sender. No column, log or answer holds it.</details>
6. Why does `api.js` give the page nothing useful for a 429?
   <details><summary>Answer</summary>`KIND_BY_STATUS` has no 429, so it is `server`. The page reads `err.code` (`too_many_codes`, `no_resend_left`).</details>

## Gotchas hit

- **A real Brevo key reached the tests** → the first composition test ran with the key from `.env` and probably sent real requests → `pytest-env` blanks `BREVO_API_KEY` and `EMAIL_FROM` in `pyproject.toml`.
- **Every existing API test got 403** → `IsParticipant` now checks verification → a `verify()` builder, called by the five `sign_up` helpers.
- **The format hook removed new imports** → it runs `ruff --fix` on each edit, before the usage exists → write the usage first, or the import and its use in one edit.
- **A test inserted above its `@pytest.mark.parametrize`** → "function uses no argument" → put the new test above the decorator.
- **An empty code answered a blank-field error** → DRF refuses a blank `CharField` before the domain sees it → `allow_blank=True`, so the domain gives the one answer.
- **The Escape test passed on the first run** → a test never seen failing proves nothing → I removed the two handlers in a copy, and it failed. Do this with any check that passes first time.

## Still unclear

- The participant lock on Postgres: written, never run. The race test is skipped on SQLite.
- Why `PasswordHasher` (slow, salted) suits a 6-digit code, and what a leaked hash costs: 10^6 guesses, so the 10-minute life is the real protection.
- The browser event order when Escape closes a `<dialog>` twice. I handled it, and did not trace it.
- The Japanese strings are a first draft.
