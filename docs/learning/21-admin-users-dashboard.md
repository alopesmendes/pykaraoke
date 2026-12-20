# 21: Admin users dashboard

*What to learn from the paginated user list, its filters, the user page and deleting a user. Milestone 3.*

**Shipped:** `GET /api/admin/participants/` (pages, search, status for one event), `GET` and `DELETE /api/admin/participants/<id>/`, and the pages `admin/participants.html` and `admin/participant.html`.
**Files:** `domain/karaoke/rules/user_rules.py`, `application/karaoke/use_cases/users/`, `adapters/outbound/db/karaoke/repositories/participant_repository_impl.py`, `adapters/inbound/api/karaoke/views/user_views.py`, `pykaraoke/composition/users_composition.py`, `frontend/js/pages/admin-participants.js`

---

## Concepts

- **A rule written twice, kept honest by tests**: `matches_status` in the domain says what "going" or "waiting" means. The database cannot call Python, so `_filtered` in the repository says the same in SQL. The fake repository calls the domain rule; the adapter tests check the SQL gives the same answers.
- **`Exists(...)` with `OuterRef("pk")`**: a subquery per filter, so a user with two matching bans is still listed once. A JOIN would return one row per ban and break `count()` and paging.
- **`.order_by()` before `.values().annotate()`**: `Meta.ordering = ["signed_up_at"]` is added to the GROUP BY and splits the counts. An empty `order_by()` clears it. That is how `count_karaokes` stays one query.
- **A fixed query count**: page, total, karaoke counts, bans. All by `id__in`, never one query per row. `django_assert_max_num_queries` and `CaptureQueriesContext` lock it.
- **`on_delete=CASCADE` as the delete**: `ParticipantRepositoryImpl.delete` removes the row and the auth user; participations, bans, songs and duet requests follow through their foreign keys. The use case only decides who may be deleted (`check_can_delete`).
- **Where a refusal becomes a status**: `UserNotFound` is 404, `CannotDeleteSelf` and `CannotDeleteStaff` are 409, all in `refusal()`. The domain never knows about HTTP.

- **A dashboard is a plain query, not a database view**: `GET /api/admin/dashboard/` needs no migration. `GetDashboardUseCase` makes five queries (events, users, banned users, sign-ups, bans) and counts in Python.
- **One rule for every sign-up**: `signup_status` in `domain/karaoke/rules/dashboard_rules.py` puts each sign-up in exactly one of going, waiting, not_going, refused. The four counts add up to all sign-ups.

## Docs to read

- [ ] [Query expressions: `Exists` and `OuterRef`](https://docs.djangoproject.com/en/6.1/ref/models/expressions/#django.db.models.Exists). Subqueries in `filter()`.
- [ ] [Aggregation: interaction with `order_by`](https://docs.djangoproject.com/en/6.1/topics/db/aggregation/#interaction-with-order-by). The GROUP BY trap.
- [ ] [`on_delete`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.ForeignKey.on_delete). What CASCADE and SET_NULL remove.
- [ ] [DRF serializer fields: `max_value`](https://www.django-rest-framework.org/api-guide/fields/#integerfield). Validation before the ORM sees a number.

## Hands-on

- [ ] In `manage.py shell`, print the SQL of `_filtered(UserStatusFilter.GOING, event_id, "")` with `.query`. Find the `EXISTS`.
- [ ] Remove `.order_by()` in `count_karaokes`, run `test_count_karaokes_counts_accepted_going_participations_per_participant`, read the failure.
- [ ] Change `matches_status` so `waiting` ignores intent. Which tests fail, and does the SQL still agree?
- [ ] `curl` the list with `status=going` and no `event_id`, then with a made-up one. Say why one is 200 and empty, the other 404. Then call it with `event_id` and no `status`: what is `event_status` on each row, and what was it before you passed `event_id`?
- [ ] Delete a user from `admin/participant.html`, then try their old token.
- [ ] `curl` `GET /api/admin/dashboard/`, ban a waiting user from an event, call it again. Which two counts moved?

## Quiz

1. Why is `banned_from_event` also true for a global ban?
   <details><summary>Answer</summary>A global ban refuses the user in every event, as `BanRepository.is_banned_from` already answers. The filter follows the same meaning.</details>
2. A status filter that needs an event arrives without `event_id`. What does the API answer, and who decides?
   <details><summary>Answer</summary>200 with an empty page. `ListUsersUseCase` decides, using `needs_event`. The frontend only greys out the event select as a hint.</details>
3. Why does an admin get 409 when deleting another admin?
   <details><summary>Answer</summary>`check_can_delete` refuses staff and the caller, so the site can never be left without an admin.</details>
4. Why is `page=10**30` a 400 and not a page past the end?
   <details><summary>Answer</summary>The serializer caps `page` at 100000. An offset beyond the database integer range raised an error, so it answered 500.</details>
5. What happens to the duet requests on a deleted user's songs?
   <details><summary>Answer</summary>`DuetRequestModel.song` is CASCADE, so deleting the song removes them, in the same transaction as the participant.</details>
6. A sign-up has intent going and placement refused. Which dashboard count is it in?
   <details><summary>Answer</summary>`refused`. Only intent not going wins over the placement, in `signup_status`.</details>

## Gotchas hit

- **Unbounded `page` answered 500** (found by the security review) → the offset overflowed the integer range → `max_value=100_000` and a test.
- **The fake could not filter by status** → it had no access to participations and bans → `FakeParticipantRepository(participations, bans)`, wired in the `participants` fixture.
- **Test with 50 sign-ups took 20 seconds** → each sign-up hashes a password → one test compares the query count at 3 and 12 users. The repository test keeps sizes 5 and 50.
- **A ban moved a person from `waiting` to `not_going`** → banning from an event sets the sign-up to not going and refused, and not going wins in `signup_status` → expect it in the dashboard; the API test shows it.
- **My own test data was wrong** → "anna" does not contain "ana" → the test name said "narrows"; the data did not. Read a red test before blaming the code.

## Still unclear

- `transaction.atomic()` nested in `@transaction.atomic`: it becomes a savepoint. Why is the inner one harmless?
- A refresh request that lands between `revoke_all` and the delete leaves a token that gives 500, not 401. The cause is in simplejwt. Not fixed here.
- Search sends a full name in a GET query string. Does Render keep query strings in its logs? `SECURITY.md` says personal data never reaches logs.
