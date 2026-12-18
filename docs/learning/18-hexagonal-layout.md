# Ports and adapters: one thing per file

> **Level:** intermediate
> **Feature:** #47, restructure with no behaviour change

## Concepts

- **Port and adapter**: a port is an abstract class the core owns (`SongRepository`); an adapter
  implements it with a real technology (`SongRepositoryImpl`).
- **Dependency direction**: `domain/` and `application/` never import Django or `adapters/`.
- **Use-case class**: ports arrive in `__init__`, one command or query goes into `execute`.
- **Composition root**: `pykaraoke/composition/` is the only package that picks real adapters
  (`adapter_factories.py`) and opens transactions (`<feature>_composition.py`).
- **Dependency injection by hand**: use cases get their ports as constructor arguments, with no
  container library.
- **Django app label**: it names the tables and migration history, so the app could move folders
  without a migration.
- **Fakes**: in-memory implementations of the ports, so use cases run without a database.
- **Boundary test**: `tests/test_architecture.py` parses every source file with `ast` and fails on
  an import the layer may not make. The rule is checked, not remembered.
- **An inbound adapter that is not HTTP**: a management command calls `composition/` like a view.
  Django finds commands only in an installed app, so `adapters/inbound/cli/` is an app with no model.
- **Entity invariant or rule on new input**: the 6-hour limit is in `event_rules.py`, not in
  `Event.__post_init__`, because `__post_init__` also runs when a stored row loads.
- **Coverage `source`**: only the folders listed there are measured. It listed one of four.

## Docs to read

- [Django: applications and `AppConfig.label`](https://docs.djangoproject.com/en/6.1/ref/applications/)
- [Django: organizing models in a package](https://docs.djangoproject.com/en/6.1/topics/db/models/#organizing-models-in-a-package)
- [Python: `abc`](https://docs.python.org/3/library/abc.html)
- [Python: `functools.cache`](https://docs.python.org/3/library/functools.html#functools.cache)
- [Cosmic Python: dependency injection](https://www.cosmicpython.com/book/chapter_13_dependency_injection.html)
- [Cosmic Python: repository pattern](https://www.cosmicpython.com/book/chapter_02_repository)

## Hands-on

- [ ] Follow one request, `POST .../playlist/`, from `urls.py` to the database. Write down each file.
- [ ] Add `import django` to a domain file and run `uv run pytest tests/test_architecture.py`.
- [ ] Set `source` in `[tool.coverage.run]` back to `["pykaraoke"]`, run `make cov`, then undo.
- [ ] Remove one method from `FakeSongRepository` and read the error pytest gives.
- [ ] Remove one import from `models/__init__.py`, run `makemigrations --check --dry-run`, undo.
- [ ] In `adapter_factories.py`, make `song_repository()` return the fake, open the site, undo.
- [ ] Add a read-only use case (count the songs of an event) with its test first.

## Quiz

1. Why can `DeleteEventUseCase` be tested without a database?
   <details><summary>Answer</summary>It only knows ports, and the test passes fakes.</details>
2. Why did moving the Django app need no migration?
   <details><summary>Answer</summary>The app label stayed <code>karaoke</code>. Tables and migration history use the label, not the folder.</details>
3. A singer stops going. Where is their playlist withdrawn?
   <details><summary>Answer</summary>In <code>UpdateParticipationUseCase</code>, which runs <code>WithdrawSongsIfNotSingingUseCase</code>. It used to be in the wiring.</details>
4. Where is the transaction opened, and why not in the use case?
   <details><summary>Answer</summary>In <code>composition/</code>, so the use case imports no Django.</details>
5. Why did `abstractclassmethod` go?
   <details><summary>Answer</summary>Deprecated since Python 3.3, and the ports are used through instances.</details>
6. Why is only `song_metadata_gateway()` cached?
   <details><summary>Answer</summary>The instance keeps the Spotify token. The other adapters hold no state.</details>

7. Why is the 6-hour limit not in `Event.__post_init__`?
   <details><summary>Answer</summary>Loading a stored event runs it too, so an event saved before the limit would stop loading. The limit applies to new input only, in a rule the use case calls.</details>
8. Why could coverage read 100% on 231 statements?
   <details><summary>Answer</summary><code>source</code> listed only <code>pykaraoke</code>. With all four folders it is about 98% of 2800.</details>

## Gotchas

- **`monkeypatch` targets where a name is looked up** → patch
  `playlist_composition.song_metadata_gateway`, not the one in `adapter_factories`.
- **Two `add_event` helpers with different default capacities** → merging test helpers would have
  changed what some tests assert → one was renamed `add_big_event`.
- **The format hook deletes an import it sees as unused** → adding an import in one edit and its use
  in the next loses the import. Add both in one edit.
- **A management command outside an installed app is invisible** → `manage.py` says "Unknown
  command". Move the command, add the app to `INSTALLED_APPS`.
- **This restructure was scripted by Claude**: read a few use cases against `git show HEAD:` of the
  old `services.py` to make sure you follow each rule.
