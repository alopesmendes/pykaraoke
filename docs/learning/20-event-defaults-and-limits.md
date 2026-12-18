# 20: Event defaults and limits

*What to learn from creating an event with defaults, and from the new 3-invite limit. Milestone 3.*

**Shipped:** `POST /api/admin/events/` accepts an empty body, the admin form starts filled in, a participant brings at most 3 invites, a night has at most 20 seats, and the place is a link.
**Files:** `domain/karaoke/rules/event_rules.py`, `application/karaoke/use_cases/events/create_event_use_case.py`, `application/karaoke/commands/events/create_event_command.py`, `adapters/inbound/api/karaoke/serializers/event_serializers.py`, `frontend/js/ui/event-defaults.js`, `frontend/js/pages/admin-events.js`

---

## Concepts

- **A rule that takes the clock as an argument**: `next_event_start(now)` never calls `datetime.now()`, so a test passes any moment (a Saturday at 17h59, at 18h00) and the answer is fixed. The use case gets `now` from the command; the view reads the real clock.
- **`zoneinfo.ZoneInfo("Europe/Paris")`**: `now.astimezone(PARIS)` turns UTC into the Paris wall clock before taking the weekday. Friday 23h30 UTC is already Saturday in Paris. `timedelta` on an aware datetime moves the wall clock, so 18h00 stays 18h00 across the summer clock change.
- **A limit that is not an entity invariant**: `Participation.__post_init__` only refuses negatives. `check_new_invites` is called when the count is set, because rows stored with 5 invites must still load. The same shape as `check_new_event_duration`.
- **Defaults live in the use case, not the serializer**: the serializer sets `required=False` and leaves the key out. The command holds `None`, and the use case tests `is None`. With `or`, an explicit `capacity=0` would silently become 12.
- **`input.defaultValue` and `form.reset()`**: `reset()` restores the `value` attribute, not what JS typed in. Setting `defaultValue` changes that attribute, so the start date comes back after a reset.
- **One constant per meaning**: `MAX_INVITES` was reused as the capacity maximum because both were 32767 by chance. Now `MAX_CAPACITY = 20` (a new event, checked like the length) and `MAX_INVITES = 3` are separate.

## Docs to read

- [ ] [`zoneinfo`](https://docs.python.org/3/library/zoneinfo.html). Aware datetimes and `astimezone`.
- [ ] [DRF Serializer fields: `required`](https://www.django-rest-framework.org/api-guide/fields/#required). Why a missing key is absent from `validated_data`.
- [ ] [HTMLInputElement `defaultValue`](https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/defaultValue). The link to `reset()`.

## Hands-on

- [ ] Call `next_event_start` in `manage.py shell` with a Saturday at 17h59, 18h00 and 18h01 Paris time. Explain each result.
- [ ] Change `check_new_invites` to `>=` and read which tests fail.
- [ ] Open `admin/events.html`, edit every field, press reset and watch the start date return.
- [ ] `POST` `{"capacity": 0}` and `{}` to `/api/admin/events/`. Say why one is 400 and the other 201.

## Quiz

1. Why does `next_event_start` take `now` as a parameter?
   <details><summary>Answer</summary>So a test controls the clock. The rule stays pure and needs no mocking.</details>
2. A participation stored with 5 invites changes only its intent. Does it fail?
   <details><summary>Answer</summary>No. `check_new_invites` runs only when the command carries `invites`.</details>
3. Why `is None` and not `or` when applying defaults?
   <details><summary>Answer</summary>`0` is falsy. `or` would replace an explicit `capacity=0` with the default and hide the validation error.</details>
4. The admin is in Tokyo and leaves the start out. Which Saturday does the form show, and which does the API use?
   <details><summary>Answer</summary>The form uses the browser's local Saturday 18h00; the API uses Saturday 18h00 in Paris. They differ.</details>
5. Why is the 3-invite limit not in `Participation.__post_init__`?
   <details><summary>Answer</summary>Stored participations above 3 must still load. An invariant would make them fail to build.</details>

## Gotchas hit

- **Existing tests built `CreateEventCommand` without `now`** → `now` became required so the default start has a clock → added `now=NOW` to each call.
- **A test used 10 invites on change** → the new limit refuses it → changed it to 3, still above the seats.
- **An API test expected 400 for a missing length** → now 201 with 180 → replaced by tests of the defaults.
- **`javascript:` in a place** → an `href` built from user text can run script → `placeUrl` only returns http(s) URLs, else the place stays text.
- **Two requirements were already done in #48** (360 minutes, password 8 to 24) → only tests were added.

## Still unclear

- The create form's prefill and reset were checked by reading the code and by node tests of the date helper, not by clicking in a browser.
- Why `datetime-local` has no offset, and how `new Date(value)` reads it.
