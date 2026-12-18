# 16: Backend prerequisites for the frontend

> **Update (#47):** the code moved to ports and adapters. Paths and function names below are as they were then; see [18](18-hexagonal-layout.md) for where each thing lives now.

*What to learn from the frontend's API additions. Milestone 3.*

**Shipped:** `GET /api/me/`, `GET /api/me/participations/`, the duet-request inbox, `seats_taken`
on the admin event list, `POST /api/token/refresh/`, and CORS for the local frontend.
**Files:** `application/karaoke/events.py` (`get_profile`, `list_all_events`), `application/karaoke/playlist.py` (`list_duet_inbox`),
`application/karaoke/interfaces.py` (`list_all`), `infrastructure/db/karaoke/repositories.py`,
`interface/api/karaoke/{views,serializers,urls}.py`, `pykaraoke/settings/{base,dev}.py`,
`tests/interface/test_frontend_api.py`, `tests/application/test_frontend_reads.py`

---

## Concepts

- **One query, rule kept in the domain**: `list_all_events` fetches every participation in one
  query and groups them in Python, then calls the domain's `seats_taken`. An aggregate in the ORM
  would have been faster, but it would have copied the "accepted and going, plus invites" rule into
  `infrastructure/`. The repository maps rows; the domain decides.
- **Ports and fakes**: `ParticipationRepository.list_all` is an abstract method. The in-memory
  fake in `tests/application/conftest.py` must implement it too, or the fake cannot be created.
  That is how the port is kept honest.
- **Refresh rotation and blacklist**: with `ROTATE_REFRESH_TOKENS` and `BLACKLIST_AFTER_ROTATION`,
  each refresh returns a new refresh token and blacklists the old one. Reusing the old one gives
  401. A global ban calls `revoke_all`, so a banned person cannot renew.
- **Middleware order**: `CorsMiddleware` sits after WhiteNoise and before `CommonMiddleware`, so
  preflight `OPTIONS` requests are answered before anything else runs.
- **Env default that differs by settings module**: `base.py` reads `CORS_ALLOWED_ORIGINS` with an
  empty default. `dev.py` reads the same key with `http://localhost:5500`. Production gets the
  empty list, unless the environment sets the key.
- **404, 401, 403 by caller**: admin routes answer 404 to non-staff; a visitor with no valid token
  gets 401; a signed-in caller with no song in an event gets 403 on the duet inbox.

## Docs to read

- [ ] [Django: `Model.objects` and aggregation](https://docs.djangoproject.com/en/6.1/topics/db/aggregation/).
  Why the seat count could be an aggregate, and why it was not.
- [ ] [django-cors-headers: configuration](https://github.com/adamchainz/django-cors-headers#configuration).
  `CORS_ALLOWED_ORIGINS`, and why the middleware must come early.
- [ ] [SimpleJWT: refresh token rotation](https://django-rest-framework-simplejwt.readthedocs.io/en/latest/settings.html#rotate-refresh-tokens).
  `ROTATE_REFRESH_TOKENS` and `BLACKLIST_AFTER_ROTATION`.

## Hands-on

Do these in this repo, without Claude.

- [ ] Open `tests/interface/test_frontend_api.py`. Pick one test and say which status code it
  expects and why. Then change the expected code and read the failure message.
- [ ] Remove `CorsMiddleware` from `MIDDLEWARE` and run the CORS tests. Put it back, and say what
  the preflight test was checking.
- [ ] In `interface/api/karaoke/views/events.py`, find where `is_staff` comes from in `MeView`. Trace it back
  through the JWT authentication to the Django user row, and say why the view does not query the
  staff flag itself.
- [ ] Run `python -m pytest tests/application/test_participation.py -k admin_list -v` and read what
  each test asserts about closed events and seats.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why does `list_all_events` group participations in Python instead of using a database `Sum`?
   <details><summary>Answer</summary>So the seat rule (accepted, going, plus invites) stays in the domain's `seats_taken`. The repository only maps rows, and the rule cannot drift in SQL.</details>
2. After a successful `POST /api/token/refresh/`, the client sends the old refresh token again. What status comes back, and why?
   <details><summary>Answer</summary>401. With rotation and blacklisting, the old token was blacklisted when it was used.</details>
3. Which status should a visitor with no token get on `/api/me/`, and which on `/api/admin/events/`?
   <details><summary>Answer</summary>401 on `/api/me/`, which is a participant route. 404 on the admin route, so the admin route does not show it exists.</details>
4. A request arrives from `https://evil.example.com`. Does it get an `Access-Control-Allow-Origin` header in production? Why?
   <details><summary>Answer</summary>No. Production's `CORS_ALLOWED_ORIGINS` is empty, so no origin is allowed. CORS does not stop the request; it stops the browser showing the response.</details>
5. Why must a fake repository implement a new abstract method, even if the test never calls it?
   <details><summary>Answer</summary>Python refuses to instantiate an ABC subclass that leaves an abstract method unimplemented, so the fake cannot be created at all.</details>

## Gotchas hit

- **A seat count that was off by one in my own test** → I had written the expected total by hand
  and got the arithmetic wrong (1 + 2 guests, plus 1 = 4, not 5) → the service was right; the test
  now states the sum in a comment.
- **An old share test failed on `master`** → the second YouTube link was looked up live, so the
  real length (214 s) replaced the typed one (1200 s). The test only worked with the network off →
  the lookup is stubbed to fail in that one test, so the typed lengths are the ones used.
- **A new port broke the fake** → `ParticipationRepository` gained `list_all`, and the fake in
  `conftest.py` did not have it → add the method to the fake in the same change.

## Still unclear

- `list_all` loads every participation in the database. That is fine for a friends' site, but it
  grows with the history. An aggregate query is the fix if it ever matters.
- Why `ParticipantNotFound` maps to 401 and not 404. The reasoning is that the token names someone
  who is gone, so the caller must sign in again.
- The duet inbox returns 403 to a participant with no songs, where a simple list would return an
  empty list. This follows the approved Tests checklist; the trade-off is worth a second look.
