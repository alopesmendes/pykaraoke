# 30: Guests and the sheet import

*What to learn from guests and the sign-up sheet import. Milestone 3.*

**Shipped:** an admin imports the sign-up sheet of one evening (CSV, or a JSON row list). Guests are created, linked to
their evenings, and signed in by pseudo alone. Finished guests are deleted by the deadline run
`place_due_events`, once an evening is over; no scheduler runs that yet.
**Files:** `domain/karaoke/rules/guest_rules.py`, `application/karaoke/use_cases/guests/import_guests_from_csv_use_case.py`,
`application/karaoke/use_cases/guests/delete_finished_guests_use_case.py`,
`adapters/inbound/api/karaoke/parsers/guest_csv_parser.py`, `adapters/outbound/db/karaoke/migrations/0011_guests.py`,
`adapters/outbound/db/karaoke/repositories/participant_repository_impl.py`

---

## Concepts

- **Partial unique constraints**: `UniqueConstraint(..., condition=...)` makes the rule "one pseudo
  per role" possible. Without the condition, a guest and a user with the same pseudo would collide.
- **Identity by a natural key, and by an external id**: a guest is matched by pseudo (people type
  it again next time), a participation by the Google Form response id (the sheet's own identity).
  A re-import then updates instead of duplicating.
- **Rows as data, rules as code**: the CSV parser only reads text. The domain rules check each row.
  A bad row becomes an entry in the report, and the other rows still go in.
- **A token needs a user row**: simplejwt names the user from the token. A guest has no password, so
  the guest's auth user gets an unusable password (`set_unusable_password`): it exists, and nothing
  can sign in with a password.
- **Filtering by viewer, decided in the application**: a guest lists only their events. The view
  passes who is asking (id and role); the use case decides what they see.

## Docs to read

- [ ] [Django: Constraints, `UniqueConstraint` with `condition`](https://docs.djangoproject.com/en/6.1/ref/models/constraints/#uniqueconstraint). Why the rule is per role.
- [ ] [Django: `AbstractBaseUser.set_unusable_password`](https://docs.djangoproject.com/en/6.1/topics/auth/customizing/#django.contrib.auth.models.AbstractBaseUser.set_unusable_password). Why a guest has an account and no password.
- [ ] [Python: `csv.DictReader`](https://docs.python.org/3/library/csv.html#csv.DictReader). How the header row becomes keys, and `line_num`.

## Hands-on

- [ ] Run the import on a small CSV with one bad status. Read the report: which line, which code.
- [ ] Import the same file twice. Check that the second report says `skipped`, and that no row was added.
- [ ] Delete the `unique_guest_pseudo_ci` constraint in a scratch copy and see the test that catches it.

## Quiz

1. Why can a guest and a user share a pseudo, while two guests cannot?
   <details><summary>Answer</summary>The constraint is per role: `unique_user_pseudo_ci` covers users, `unique_guest_pseudo_ci` covers guests. They are two people.</details>
2. Why does a guest need an auth user if the guest has no password?
   <details><summary>Answer</summary>Tokens name their user by id (`USER_ID_FIELD = username`). Without a row, `JWTAuthentication` cannot load the guest and every request is refused.</details>
3. What does a re-import match a participation by?
   <details><summary>Answer</summary>The Google Form response id, per event. The guest is matched by pseudo. Both together make a re-import idempotent.</details>

## Gotchas hit

- **The pseudo went into `Remarques`** → the Apps Script only recognised the `Nom` question, so the
  pseudo answer fell through to the free-text column → the script must read `Pseudo`. Still to do in the script.
- **Two guests and users shared one dict in the fake** → a guest with a user's pseudo overwrote the
  user → guests are kept in their own dict in `FakeParticipantRepository`.
- **The migration pre-check could never fail** → the old `unique_pseudo_ci` already forbade every
  duplicate, so the per-role rule is looser. The guard is still there, as the requirement asks, and its test
  drops the old index inside a rolled-back transaction to plant duplicates.
- **Locale files were not sorted** → rewriting them with `json.dumps(sorted(...))` changed 119 lines →
  insert the key as one line, and check the diff.

## Still unclear

- The scheduler that runs `place_due_events`, and with it the guest cleanup: the command exists, nothing calls it yet.
- Why the route permission must check the role claim and not the guest's data: a guest's token names a real user, so every event route had to be closed by name. The guest rule now lives in per-route permissions: `IsLinkedParticipant` for the event reads, `IsPlaylistParticipant` for the playlist and duets.
