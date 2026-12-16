# 15: Event playlist with time budget

> **Update (#47):** the code moved to ports and adapters. Paths and function names below are as they were then; see [18](18-hexagonal-layout.md) for where each thing lives now.

*What to learn from the playlist. Milestone 3.*

**Shipped:** each going participant adds YouTube or Spotify songs to an event's playlist. Lengths
are looked up (or typed by hand) and split against an even time share. Duplicates are refused,
duets need the owner's yes, and the list is paginated.
**Files:** `domain/karaoke/playlist.py`, `application/karaoke/playlist.py`,
`infrastructure/external/song_metadata.py`, `infrastructure/db/karaoke/models.py`,
`infrastructure/db/karaoke/migrations/0005_playlist.py`, `interface/api/karaoke/views/playlist.py`,
`pykaraoke/composition.py`

---

## Concepts

- **Pure rules in `domain/`**: `check_share_open` and `time_share_seconds` take numbers and return
  or raise. No ORM, no clock: `now` is passed in. That is why 56 domain tests run in 0.06 s.
- **Ports and fakes**: `SongMetadataGateway` is an ABC in `application/`. The service calls
  `fetch()` and never knows whether it is YouTube, Spotify or a fake. `FakeSongMetadata` in
  `tests/application/conftest.py` raises `SongLookupFailed` for unknown tracks, as the real
  client does when a key is missing.
- **Injected transport**: `SongMetadataClient(request_json=...)` takes the function that does the
  HTTP call. Tests pass a script; production uses `urlopen`. No test touches the network.
- **Unique constraint as the duplicate guard**: `UniqueConstraint(event, provider, external_id)`
  stops two parallel requests from both adding a song. The repository catches `IntegrityError`,
  looks the existing row up, and raises `SongAlreadyAdded` with its id.
- **Fixed query count**: `list_playlist` reads the count, one page, the duets and the names in
  four queries, whatever the page size. `django_assert_max_num_queries` locks it.

## Docs to read

- [Django: Constraints reference, UniqueConstraint](https://docs.djangoproject.com/en/6.1/ref/models/constraints/#uniqueconstraint).
  Why the constraint, not a check in Python, is the guard.
- [Django: Database transactions, atomic()](https://docs.djangoproject.com/en/6.1/topics/db/transactions/#django.db.transaction.atomic).
  Why `IntegrityError` inside `atomic()` leaves the outer transaction usable.
- [Python: dataclasses.replace](https://docs.python.org/3/library/dataclasses.html#dataclasses.replace).
  How the frozen `Song` and `Participation` are "updated".
- [Python: urllib.request.urlopen](https://docs.python.org/3/library/urllib.request.html#urllib.request.urlopen).
  The only outbound call, with its timeout.

## Hands-on

Do these in this repo, without Claude.

- [ ] Change `AVERAGE_SONG_SECONDS` in `domain/karaoke/playlist.py`, then run
  `pytest tests/domain/test_playlist_rules.py -k approx`. Predict the failure before running.
- [ ] Remove `unique_song_per_event` from `SongModel.Meta` in a scratch branch, run
  `pytest tests/infrastructure/test_song_repository.py`, and read which test catches it. Then
  restore it.
- [ ] Add a `print` inside `list_playlist` in `application/karaoke/playlist.py` and count the
  queries with `make dev` and Django's debug toolbar at two page sizes.
- [ ] Run `python manage.py shell` and call `parse_song_url` on five links you pick yourself.
- [ ] Trace `DurationRequired`: from `playlist._lookup` to `_song_refusal` in `views/playlist.py`, to the JSON
  body with `"code": "duration_required"`. Name each file it passes through.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. A singer has used 1800 s of a 1800 s share. Can they add a 60 s song? Why?
   <details><summary>Answer</summary>No. The soft limit refuses when used is at or over the share. Only a singer under the share may add one more song, even if it crosses.</details>
2. Why does `parse_song_url` never fetch the link?
   <details><summary>Answer</summary>It only reads the track id. Fetching a user-supplied URL would let a link make the server call any address (SSRF). The id goes to the fixed API hosts.</details>
3. Two requests add the same YouTube video at the same instant. Which layer makes sure only one wins, and how?
   <details><summary>Answer</summary>The database, through `UniqueConstraint` on (event, provider, external_id). The loser's insert fails and the repository maps it to `SongAlreadyAdded`.</details>
4. Why does `FakeSongRepository` sort by `(added_at, id)`, and why did a test need distinct `added_at` values?
   <details><summary>Answer</summary>The real query orders the same way. Songs added at the same instant tie, and a tie makes page order arbitrary, so the pagination test must give each song its own time.</details>
5. A singer stops going. Why is `withdraw_songs` called from `composition.py` and not from `services.update_participation`?
   <details><summary>Answer</summary>The services keep to one job each: the participation service changes the placement, the withdrawal service removes songs. Composition runs both in one `atomic()` block, so a failure rolls back both. The existing participation tests keep their signatures.</details>

## Gotchas hit

- **Branch cut from an old commit** → the feature branch was created from `8195280`, before the
  participation work. The PR diff showed #38 and #39 as deleted → `git merge master` into the
  branch (a rebase was blocked by the permission rules). Check `git merge-base` before coding.
- **Two `test_playlist.py` files** → pytest refuses duplicate basenames in different folders
  ("import file mismatch") → rename one to `test_playlist_rules.py`.
- **Test values outside the bound** → a manual length of 1800 s broke `check_manual_duration`
  (max 1200 s) → the test was wrong, not the rule. Long tracks now come from the fake lookup, as
  they would in production.
- **SQLite and Postgres word unique errors differently** → matching `"unique_duet_per_song"` in
  the `IntegrityError` text passed on Postgres and failed on SQLite → look the row up after the
  failed insert, which works on both.
- **A chained shell command stopped silently** → a BSD `sed -i '1i ...'` failed, and the `&&`
  after it skipped the file write → check each step's exit code before the next one.

## Still unclear

- `select_for_update()` in `DjangoEventRepository.lock`: correct under real concurrency, but no
  test runs two transactions at once.
- Nested `transaction.atomic()` as a decorator on composition functions: savepoints, and what a
  failed inner block does to the outer one.
- Calling an external HTTP API while holding the event's row lock in `add_song`. Fine at this
  size; the trade-off is not measured.
