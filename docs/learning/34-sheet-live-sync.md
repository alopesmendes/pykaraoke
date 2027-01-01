# 34: Sheet live sync: a shared secret header, and who is refused where

*What to learn from issue #87. Milestone 3.*

**Shipped:** the sheet's script can push an evening's rows to `/api/admin/guests/import/` with the
`X-Sync-Token` header, and only that route accepts it. A wrong or unset token answers 404, and the
other admin routes refuse it too.
**Files:** `adapters/inbound/api/karaoke/authentication.py`, `permissions.py`,
`views/guest_views.py`, `pykaraoke/settings/base.py`, `tests/adapters/inbound/api/test_guests_api.py`,
`docs/apps-script/sheet-sync.gs` (Apps Script, outside the Python app)

---

## Concepts

- **`request.headers` and DRF authenticators**: DRF runs `authentication_classes` in order. Each
  returns `None` ("not mine, try the next") or `(user, auth)`. The JWT class returns `None` when
  there is no `Authorization` header, so the sync class gets its turn. Without that, the two
  would block each other.
- **Constant-time comparison, `hmac.compare_digest`**: `==` stops at the first different byte, so a
  caller can time guesses. `compare_digest` takes the same time whatever the mismatch. It works on
  bytes, hence the `.encode()` calls.
- **Permission classes that raise vs return**: `IsAdminOr404` raises `Http404` for an anonymous
  caller instead of returning `False`. That means `IsAdminOr404 | IsSyncClient` would never reach the
  second operand for an anonymous request. The sync case gets its own class, `IsAdminOrSyncOr404`.
- **Blank settings are not secrets**: `env(..., default="")` gives `""`. A header sent as `""` then
  equals the setting `""` under `compare_digest`. The check `if not configured` is what keeps an
  unset token from letting an empty header in.
- **`pytest-django`'s `settings` fixture**: it changes a setting for one test and restores it after,
  so `settings.KARAOKE_SYNC_TOKEN = ...` never leaks into another test.

## Docs to read

- [ ] [DRF: Authentication, custom authentication](https://www.django-rest-framework.org/api-guide/authentication/#custom-authentication). Why returning `None` matters.
- [ ] [DRF: Permissions, operators `&` and `|`](https://www.django-rest-framework.org/api-guide/permissions/#operators). Why an operator can skip a class that raises.
- [ ] [Python: `hmac.compare_digest`](https://docs.python.org/3/library/hmac.html#hmac.compare_digest). What "constant time" covers and what it does not.
- [ ] [Apps Script: Installable triggers](https://developers.google.com/apps-script/guides/triggers/installable). Why a simple `onEdit` cannot call `UrlFetchApp`.

## Hands-on

Do these in this repo, without Claude.

- [ ] Remove `"SyncTokenAuthentication"` from `guest_views.py` and run `uv run pytest tests/adapters/inbound/api/test_guests_api.py -k sync`. Read which test fails and why.
- [ ] In `authentication.py`, delete the `if not configured or` part and keep only `hmac.compare_digest`. Run the `no_sync_token_is_configured` test. Explain the result in one sentence.
- [ ] Send a push with `curl -H "X-Sync-Token: wrong" ...` to a local dev server and read the status code.
- [ ] Open `docs/apps-script/sheet-sync.gs` and find the three places where the existing script must change. Say why `onEdit` must be renamed.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why does `SyncTokenAuthentication` return `None` when the header is missing, instead of raising?
   <details><summary>Answer</summary>`None` tells DRF to try the next authentication class. Raising would stop the chain, and the JWT admin route could not be reached by a request that carries no sync header.</details>
2. Why is `if not configured` checked before `hmac.compare_digest`?
   <details><summary>Answer</summary>An empty header and an empty setting are equal, so `compare_digest` would accept them. The explicit check refuses every request while no token is configured.</details>
3. What does `IsAdminOr404 | IsSyncClient` get wrong for an anonymous request?
   <details><summary>Answer</summary>`IsAdminOr404` raises `Http404` rather than returning `False`, so the exception leaves the operator before the second class runs. The sync class is never reached.</details>
4. Why does a 404 answer for a wrong token fit the existing design?
   <details><summary>Answer</summary>The admin routes answer 404 to anyone not proven, so they do not reveal that they exist. A bad JWT already does this, and the sync token follows the same rule.</details>

## Gotchas hit

- **Ruff S105 "possible hardcoded password" on `SYNC_TOKEN_HEADER`** → the rule flags names that
  contain "TOKEN" when assigned a string → renamed to `SYNC_HEADER`. The header name is not secret.
- **The JSON row list already existed (#75)** → I first planned a new JSON test, but
  `test_json_row_list_imports_like_the_file` already covered it → reused it, and wrote only the
  sync-token tests. Check what exists before writing a test.
- **Apps Script trigger names** → a timer handler named `synchroniserEnAttente_` cannot be used as a
  trigger, because a trailing underscore makes a function private → renamed without the underscore.
  Not yet run in a real sheet; this comes from the Apps Script docs.

## Still unclear

- How drf-spectacular describes a custom authentication class that has no schema extension. The
  gate passed, but I did not read the generated OpenAPI output for this route.
- Whether Apps Script `UrlFetchApp` quotas matter at the volume of one evening's edits.
- The integration test in a real sheet (the manual checks on PR #88) is still to do.
