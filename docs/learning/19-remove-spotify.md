# 19: Remove Spotify, YouTube only

*What to learn from removing a feature cleanly. Milestone 3.*

**Shipped:** the playlist accepts YouTube links only. Spotify links are refused, the Spotify lookup
and its keys are gone, and a migration deleted the Spotify songs already stored.
**Files:** `domain/karaoke/rules/playlist_rules.py`, `adapters/outbound/external/song_metadata_gateway_impl.py`,
`adapters/outbound/db/karaoke/migrations/0006_remove_spotify_songs.py`, `frontend/playlist.html`

---

## Concepts

- **Data migration (`RunPython`)**: changing the schema is not enough when rows exist. The
  migration deletes `provider = spotify` rows first, then narrows the field's choices.
- **Historical models**: inside a migration, `apps.get_model()` gives the model as it was at that
  step, not your current class. Importing `SongModel` there would break later.
- **Cascade on delete**: deleting a song deletes its duet requests (`on_delete=CASCADE`). The
  migration relies on it instead of deleting them by hand.
- **`choices` is not a database constraint**: narrowing it produces an `AlterField` that changes
  no SQL, so old rows stay until something deletes them.
- **Removing from the inside out**: domain first (the rule), then adapters, then settings and
  docs. Tests written first show what still depends on the old behaviour.
- **Hermetic tests**: a test must not depend on the machine's environment (a YouTube key) or the
  network. Stub the gateway.

## Docs to read

- [ ] [Migrations: data migrations](https://docs.djangoproject.com/en/6.1/topics/migrations/#data-migrations). Why `RunPython` takes `apps`.
- [ ] [`RunPython`](https://docs.djangoproject.com/en/6.1/ref/migration-operations/#runpython). The reverse function and `noop`.
- [ ] [`ForeignKey.on_delete`](https://docs.djangoproject.com/en/6.1/ref/models/fields/#django.db.models.ForeignKey.on_delete). What `CASCADE` removes.

## Hands-on

Do these in this repo, without Claude.

- [ ] Run `uv run python manage.py sqlmigrate karaoke 0006` and explain why the `AlterField` prints no SQL.
- [ ] Read `tests/adapters/outbound/db/karaoke/test_remove_spotify_songs_migration.py` and say why it needs `transaction=True`.
- [ ] Temporarily import `SongModel` in the migration and think about what would break once the model changes again.

## Quiz

1. Why does the migration delete the rows before the `AlterField`?
   <details><summary>Answer</summary>The field's choices do not stop old values, but keeping Spotify rows would leave songs the code can no longer read. The data is cleaned in the same migration.</details>
2. Why use `apps.get_model` and not import `SongModel`?
   <details><summary>Answer</summary>The migration must work with the model as it was at that step; the current class may have changed.</details>
3. What happens to a song's duet requests when the song is deleted?
   <details><summary>Answer</summary>They are deleted too, because the foreign key uses `CASCADE`.</details>
4. Can this migration be reversed to get the songs back?
   <details><summary>Answer</summary>No. The reverse is `RunPython.noop`; the deleted rows are gone.</details>

## Gotchas hit

- **API tests reached the real YouTube API** → they used a Spotify URL, which failed its lookup because no Spotify key existed; as YouTube URLs they used the key in the environment → the whole test file now stubs the gateway.
- **`sed -i` failed on macOS** → BSD `sed` needs `-i ''` → used `sed -i ''`.

## Still unclear

- How `MigrationExecutor` moves back and forth between states in the migration test.
- Why the gateway's `fetch` still takes a `provider` argument it no longer reads (the port keeps it).
