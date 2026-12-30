# 28: Role claim and token version: stateless tokens that can still be revoked

*What to learn from #74. Milestone 3.*

**Shipped:** the access token carries `role` and `token_version`. A role change (`make_admin`)
bumps the version and blacklists refresh tokens, so the old tokens get 401 on their next request.
A signed-in non-admin on an admin route gets 401 instead of 404.
**Files:** `adapters/inbound/api/karaoke/authentication.py`, `permissions.py`, `token_serializers.py`,
`adapters/outbound/security/token_issuer_impl.py`, `check_token_is_current_use_case.py`, migration `0008`

---

## Concepts

- **Stateless JWT vs stored state**: a signed token is checked by its signature and its expiry
  alone, with no database read. Changing the role in the database does not touch a token already
  issued. Revoking one needs a server-side check, here the `token_version` compared with the row
  on every request.
- **SimpleJWT copies custom claims from the refresh token**: `refresh.access_token` copies every
  non-reserved claim when it is read. Set `refresh["role"]` before reading `.access_token`, or the
  access token silently lacks it. See `TokenIssuerImpl.issue`.
- **DRF authentication vs permission failures**: an `AuthenticationFailed` (or `NotAuthenticated`)
  becomes 401 only when the authenticator has an `authenticate_header`. `PermissionDenied` is 403.
  `Http404` raised from an authenticator or a permission is 404. `AdminJWTAuthentication` uses this
  to answer 404 for a bad signature and 401 for a valid but out-of-date token.
- **Atomic counter update**: `update(token_version=F("token_version") + 1)` is one SQL `UPDATE`.
  Reading the value in Python, adding one and saving can lose an increment when two requests race.

## Docs to read

- [ ] [Data migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/#data-migrations).
      Why `RunPython` gets historical models from `apps`, and why a migration must not import
      `domain/`.
- [ ] [Custom authentication](https://www.django-rest-framework.org/api-guide/authentication/#custom-authentication).
      `authenticate_header` decides between 401 and 403.
- [ ] [Exceptions](https://www.django-rest-framework.org/api-guide/exceptions/). `NotAuthenticated`
      vs `PermissionDenied`.
- [ ] [SimpleJWT: tokens and claims](https://django-rest-framework-simplejwt.readthedocs.io/en/latest/tokens.html).
      `access_token` and the claims it copies.
- [ ] [F expressions](https://docs.djangoproject.com/en/6.1/ref/models/expressions/#f-expressions).
      Why `F` updates are atomic.
- [ ] [enum.StrEnum](https://docs.python.org/3/library/enum.html#enum.StrEnum). Why
      `"admin" == ParticipantRole.ADMIN` is true.

## Hands-on

Do these in this repo, without Claude.

- [ ] Sign up, sign in, and decode the access token payload (`AccessToken(token).payload`). Find
      `role` and `token_version`.
- [ ] Run `python manage.py make_admin <pseudo>` on a copy of the database. Show that the old access
      token gets 401 on `/api/me/`, then sign in again and watch the new token carry `role: admin`.
- [ ] Remove the `refuse_out_of_date_token` call from `ParticipantJWTAuthentication`, run
      `tests/adapters/inbound/api/test_role_claim_api.py`, and read which test fails and why.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why does changing `role` in the database not end a token already issued?
   <details><summary>Answer</summary>The token is checked by signature and expiry only, so the
   server never reads the database for it. The server must compare a stored value with a claim on
   each request, which is what `token_version` does.</details>
2. Why use `update(token_version=F("token_version") + 1)` and not read, add, save?
   <details><summary>Answer</summary>The increment happens in one SQL statement, so two concurrent
   bumps cannot lose one of them.</details>
3. A signed-in non-admin calls an admin route. Which status, and why not 403?
   <details><summary>Answer</summary>401. `NotAuthenticated` uses the authenticator's
   `WWW-Authenticate` header, so DRF answers 401. `PermissionDenied` answers 403.</details>
4. Why does the refresh route need its own serializer?
   <details><summary>Answer</summary>SimpleJWT checks the refresh token's signature, expiry and
   blacklist, but not `role` or `token_version`. The subclass checks them before calling `super()`.</details>
5. Why must migration `0008` not import `ParticipantRole` from `domain/`?
   <details><summary>Answer</summary>A migration is a frozen snapshot. If the domain enum changes
   later, old migrations would import the new code and could fail or change meaning.</details>

## Gotchas hit

- **Fixtures signed in before the role change** → many API tests got 401 for admin routes → the
  token was issued before `grant_staff`, so its `role` claim was still `participant`. Correct
  behaviour. Fix: `promote_to_admin()` in `tests/fakes/builders/api_builders.py` grants the role and
  signs in again.
- **Sign-up with no participant row** → `TokenIssuerImpl.issue` raised `DoesNotExist` in the
  token tests → the issuer now reads the participant row for the role. Fix: the test helper
  creates the row too.
- **Migration imported the domain enum** → the generated default was `ParticipantRole['PARTICIPANT']`
  → replaced with the plain string `"participant"`.
- **Superuser usernames are not UUIDs** → the `0008` data step raised → it skips names that do not parse.
- **BSD `sed -i` needs an empty suffix on macOS** → `sed -i 's/…/…/'` read the script as the suffix.
  Edits went through Python instead.
- **A script with a bad replacement string wrote a placeholder import** → caught by reading the
  file back. Always read the file after a scripted edit.

## Still unclear

- The auth classes read the participant row on every request. Is that cost real at this size? Measure it.
- Why DRF picks `WWW-Authenticate` from the first authenticator, and what happens when a view lists
  several.
- The shared-pseudo test (#75) is skipped in `test_role_claim_api.py` until guests exist.
