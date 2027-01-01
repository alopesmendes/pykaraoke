# 35: Sheet reset: a flag that removes what is no longer in the list

*What to learn from issue #89. Milestone 3.*

**Shipped:** the import JSON body takes `replace`. With `true`, the guests of one evening that are not
in the pushed rows are removed, with their participation. A guest left with no evening is deleted.
Site sign-ups are kept.
**Files:** `application/karaoke/use_cases/guests/import_guests_from_csv_use_case.py`,
`application/karaoke/ports/repositories/participation_repository.py`,
`adapters/inbound/api/karaoke/serializers/guest_serializers.py`,
`tests/application/karaoke/guests/test_import_guests_from_csv_use_case.py`,
`docs/apps-script/sheet-sync.gs`

---

## Concepts

- **Set membership as the "keep" test**: `wanted = {row.response_id ...}` once, then `in wanted` per
  participation. Building the set once keeps the removal linear in the number of rows.
- **Filtering by role in the use case, not in SQL**: the use case loads the participations of the
  evening and looks up each participant's role with `get_many`, then skips anyone who is not a guest.
  Simple to read and test with fakes. The cost is one extra query per evening, fine at this size.
- **Ports grow one method at a time**: `ParticipationRepository.delete(participation_id)` is added to
  the abstract class, the DB implementation, and the fake. Missing one of the three breaks either the
  real code or the tests.
- **Defaults on DRF fields**: `BooleanField(required=False, default=False)` means an old sync
  body without `replace` still works, and `validated_data["replace"]` is always present.
- **Frozen dataclass with a default**: `replace: bool = False` goes last on `ImportGuestsCommand`.
  Fields with defaults must come after fields without.

## Docs to read

- [ ] [Python: dataclasses, default values](https://docs.python.org/3/library/dataclasses.html#default-factory-functions). Why the default field must come last.
- [ ] [DRF: BooleanField](https://www.django-rest-framework.org/api-guide/fields/#booleanfield). What `required=False, default=False` does when the key is missing.
- [ ] [Python: set operations](https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset). Why a set gives O(1) membership.

## Hands-on

Do these in this repo, without Claude.

- [ ] Remove the `if guest is None or guest.role is not ParticipantRole.GUEST: continue` lines in `_remove_guests_not_in_the_sheet`, then run `uv run pytest tests/application/karaoke/guests -k replace`. Read which test fails and why.
- [ ] Send a JSON push with `"replace": true` and an empty `rows` list to a local server, then check the roster.
- [ ] In `guest_serializers.py`, remove `default=False` and run the API test `test_import_rows_replace_defaults_to_false`. Read the error.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. Why does the removal check `guest.role` before it looks at the response ID?
   <details><summary>Answer</summary>A site sign-up has no sheet response, so its ID is not in the pushed list. Without the role check, a reset would remove a participant who signed up on the site.</details>
2. Why is a guest deleted only when `list_for_participant` returns nothing?
   <details><summary>Answer</summary>A guest can be linked to several evenings. Deleting them while another evening still has a participation would remove their place there.</details>
3. What would break if `ImportGuestsFromCsvUseCase` removed missing rows before the upserts?
   <details><summary>Answer</summary>A row that was just re-sent could be removed and recreated, so its participation id would change and its seat could be lost. Removal runs after the upserts for that reason.</details>

## Gotchas hit

- **Ruff E501 on the view after adding `replace=replace`** → the constructor call went past 100 columns → wrapped the arguments on their own line.
- **Ruff I001 on the API test file** → the new import was not in sorted order → `ruff check --fix` on that file.
- **Every test in the use case file failed after the first edit** → the command had no `replace` field yet, so even old tests broke → adding the field made all 21 pass. A red run before the change is the expected red step.

## Still unclear

- Whether deleting a guest with `participants.delete` also cascades their participations in the real database. The fake does it explicitly, and the DB model uses `on_delete=CASCADE`, but no test runs against Postgres for this path.
- Whether the sheet reset should keep a copy on the site before deleting. The issue names the risk; it does not decide it.
