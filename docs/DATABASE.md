# Database

*The data model, its invariants, and how long each row is kept.*

Status: **events, participation, participants, the playlist and account verification implemented** (Milestones 2 and 3).
The purge job and the access links of the first design are not built.

## Entity relationships

```mermaid
erDiagram
  EVENT ||--o{ PARTICIPATION : "has"
  PARTICIPANT ||--o{ PARTICIPATION : "signs up to"
  PARTICIPANT ||--|| AUTH_USER : "signs in as"
  PARTICIPANT ||--o{ BAN : "is banned by"
  EVENT ||--o{ BAN : "scopes, when set"
  EVENT ||--o{ SONG : "has a playlist of"
  PARTICIPANT ||--o{ SONG : "adds"
  SONG ||--o{ DUET_REQUEST : "is asked to sing with"
  PARTICIPANT ||--o{ DUET_REQUEST : "asks"
  PARTICIPANT ||--o{ VERIFICATION_CODE : "is sent"
  PARTICIPANT ||--o| PASSWORD_RESET_REQUEST : "has one pending"
  PARTICIPANT ||--o{ PASSWORD_RESET_TOKEN : "holds links"

  EVENT {
    uuid id PK
    string title
    string place
    datetime starts_at
    int capacity
    int duration_minutes
    datetime signup_deadline
  }
  SONG {
    uuid id PK
    uuid event_id FK
    uuid owner_id FK
    string provider
    string external_id
    int duration_seconds
  }
  DUET_REQUEST {
    uuid id PK
    uuid song_id FK
    uuid requester_id FK
    string status
  }
  PARTICIPATION {
    uuid id PK
    uuid event_id FK
    uuid participant_id FK
    string intent
    string placement
    int invites
    datetime signed_up_at
  }
  PARTICIPANT {
    uuid id PK
    string fullname
    string pseudo
    datetime created_at
    datetime verified_at "null means not verified"
    string role "admin, participant or guest"
    int token_version
  }
  VERIFICATION_CODE {
    int id PK
    uuid participant_id FK
    string channel
    string code_hash
    datetime sent_at
    int failed_tries
  }
  BAN {
    int id PK
    uuid participant_id FK
    uuid event_id FK "null means global"
    datetime created_at
  }
  AUTH_USER {
    int id PK
    string username
    string password
    bool is_staff
  }
```

The `AUTH_USER` row is Django's own user, with `username` set to the participant's uuid. It holds
the password hash and the admin flag. The role itself is kept on `PARTICIPANT`, and `make_admin`
sets both, so they agree.

## EventModel

One karaoke night. Created by an admin through the API.

| Field             | Type                          | Notes                                                    |
|-------------------|-------------------------------|----------------------------------------------------------|
| `id`              | `UUIDField` (pk)              | Random, never sequential                                 |
| `title`           | `CharField(120)`              |                                                          |
| `place`           | `CharField(120)`              |                                                          |
| `starts_at`       | `DateTimeField`, indexed      | Ordering of the event list. An event is closed from here |
| `capacity`        | `PositiveSmallIntegerField`   | Seats for participants and their invites                 |
| `signup_deadline` | `DateTimeField`               | Placement runs here. Defaults to `starts_at` − 1 day     |
| `duration_minutes`| `PositiveSmallIntegerField`   | Length of the night. The API requires it; old rows read 180 |

Constraints:
- `CheckConstraint` `event_capacity_min`: `capacity >= 1`
- `CheckConstraint` `event_duration_min`: `duration_minutes >= 1`
- `ordering = ["starts_at"]`

Derived, not stored:
- `is_closed` = now is at or after `starts_at`. Closed events are hidden from participants.

## ParticipantModel

One person who has an account. Created at sign-up.

| Field        | Type                                     | Notes                                       |
|--------------|------------------------------------------|---------------------------------------------|
| `id`         | `UUIDField` (pk)                         | Also the auth user's `username`             |
| `fullname`   | `CharField(120)`                         | **PII**. Read by admins only                |
| `pseudo`     | `CharField(60)`                          | Shown to admins and to other participants   |
| `created_at` | `DateTimeField`                          |                                             |
| `verified_at`| `DateTimeField`, null                    | Null means not verified. Set by a right code or by an admin. Migration `0007` sets it to `created_at` for every account that existed before, so nobody is locked out |
| `role`       | `CharField(16)`, default `participant`   | `admin`, `participant` or `guest`. The token's `role` claim comes from here. `make_admin` sets it, and the admin flag on the auth user follows. Migration `0008` copies the existing admin flag into it |
| `token_version` | `PositiveIntegerField`, default 0     | Raised on every role change. A token carrying an older version is refused |
| `reset_last_requested_at` | `DateTimeField`, null | Starts the 60-second wait between two reset requests (#59) |
| `reset_window_started_at` | `DateTimeField`, null | Starts the 24-hour window that the reset count belongs to |
| `reset_window_count` | `PositiveSmallIntegerField`, default 0 | Reset requests in the window. Five refuse the next one |

A guest (`role = guest`, #75) is a participant imported from the sign-up sheet. The guest has an
auth user with **no usable password**, so the password sign-in always refuses it, but the token still
names a user. A guest is linked to one or more events through `ParticipationModel` rows, and is
deleted once the latest of those events is over (see [Retention](#retention)).

Constraints:
- `UniqueConstraint(Lower("pseudo"), condition: not a guest, name="unique_user_pseudo_ci")`: one
  pseudo per user, whatever its case.
- `UniqueConstraint(Lower("pseudo"), condition: a guest, name="unique_guest_pseudo_ci")`: one
  pseudo per guest, whatever its case. A guest and a user may share a pseudo: they are two people.

## ParticipationModel

One participant signed up to one event.

| Field          | Type                                   | Notes                                                         |
|----------------|----------------------------------------|---------------------------------------------------------------|
| `id`           | `UUIDField` (pk)                       |                                                               |
| `event`        | `ForeignKey(EventModel, CASCADE)`      | `related_name="participations"`                               |
| `participant`  | `ForeignKey(ParticipantModel, CASCADE)`| `related_name="participations"`                               |
| `intent`       | `CharField(16)`: `going`, `not_going`  | Set by the participant                                        |
| `placement`    | `CharField(16)`: `accepted`, `waiting`, `refused` | Set by the system at the deadline, or by the admin      |
| `invites`      | `PositiveSmallIntegerField`, default 0 | Guests. They take seats but have no account                   |
| `signed_up_at` | `DateTimeField`                        | Decides order inside a priority tier                          |
| `response_id`  | `CharField(64)`, default `""`          | The Google Form response of a guest import (#75). Empty for a sign-up made on the site |

Constraints:
- `UniqueConstraint(fields=["event", "participant"], name="unique_participation_per_event")`: one
  signed-up row per person per event.
- `UniqueConstraint(fields=["event", "response_id"], condition: response id not empty, name="unique_response_per_event")`:
  one row per form response per event. A re-import matches its row by this id and updates it.
- `ordering = ["signed_up_at"]`

### Placement lifecycle

```mermaid
stateDiagram-v2
  [*] --> waiting: sign-up before the deadline
  [*] --> accepted: sign-up after the deadline, seats left
  [*] --> waiting: sign-up after the deadline, no seats left
  waiting --> accepted: deadline run, or a seat frees up
  accepted --> refused: admin override
  waiting --> refused: admin override
```

Seats: a participation takes `1 + invites` seats only when `intent = going` and
`placement = accepted`. Anything else takes none.

Locks: every write to a placement (the deadline run, an admin override, a ban, a capacity change)
locks the event row first, in a transaction. The capacity is read again after that lock, so a change
made just before it is not missed. The lock does nothing on SQLite.

Priority at the deadline: tier A (first time, or the last signed-up event ended `waiting` or
`refused`) before tier B (the last signed-up event ended `accepted`). The previous participation is
read with `last_before`, which uses the latest earlier event the person signed up to.

## VerificationCodeModel

One code sent to a participant to verify their account.

| Field          | Type                                      | Notes                                                       |
|----------------|-------------------------------------------|-------------------------------------------------------------|
| `id`           | `BigAutoField` (pk)                       |                                                             |
| `participant`  | `ForeignKey(ParticipantModel, CASCADE)`   | `related_name="verification_codes"`                         |
| `channel`      | `CharField(8)`: `email`, `sms`            | `sms` is a valid value, but no SMS sender exists yet (#58)  |
| `code_hash`    | `CharField(128)`                          | A salted hash (`PasswordHasher`), never the code            |
| `sent_at`      | `DateTimeField`                           | Starts the 10-minute life and the 60-second wait            |
| `failed_tries` | `PositiveSmallIntegerField`, default 0    | Counted before the compare. 5 kills the code                |

Constraints:
- `Index` `verification_person_send_idx` on `(participant, sent_at)`, for "the codes of this person, oldest first".
- No column holds an email address or a phone number. The contact is used once, in memory, to send the code.

Why rows stay: the limits (4 codes per account, 100 emails per site per 24 hours) are counted from these
rows, not from a cache, because the free Render instance loses its memory each time it sleeps. Only the
newest code of a participant counts when confirming, so a new code replaces the older ones without deleting them.

## BanModel

A ban on a participant. Created by an admin, globally or for one event.

| Field         | Type                                 | Notes                                                    |
|---------------|--------------------------------------|----------------------------------------------------------|
| `participant` | `ForeignKey(ParticipantModel, CASCADE)` | `related_name="bans"`                                 |
| `event`       | `ForeignKey(EventModel, CASCADE)`, null | Null means a global ban. Set means one event only     |
| `created_at`  | `DateTimeField`                      |                                                          |

Constraints:
- `UniqueConstraint(fields=["participant"], condition=event IS NULL, name="unique_global_ban")`
- `UniqueConstraint(fields=["participant", "event"], condition=event IS NOT NULL, name="unique_event_ban")`

A plain unique constraint would not stop two global bans, because NULLs never compare equal. The
two conditional rules cover both shapes.

Effect: a global ban also appears for every event (`is_banned_from` checks both). Deleting the
event deletes its bans. Unban deletes the row, and placements already refused stay refused.

## SongModel

One song in an event's playlist, added by a participant.

| Field              | Type                        | Notes                                                    |
|--------------------|-----------------------------|----------------------------------------------------------|
| `id`               | `UUIDField` (pk)            | Random                                                   |
| `event`            | `ForeignKey` EventModel     | `CASCADE`, related name `songs`                          |
| `owner`            | `ForeignKey` ParticipantModel | `CASCADE`, related name `songs`                        |
| `provider`         | `CharField(16)`             | Always `youtube`; Spotify songs were deleted in migration 0006 |
| `external_id`      | `CharField(64)`             | The video id, parsed from the link                       |
| `url`              | `CharField(500)`            | The link as the owner sent it                            |
| `title`            | `CharField(300)`            | From the lookup, or typed by the owner                   |
| `duration_seconds` | `PositiveIntegerField`      | The length that counts against the owner's share         |
| `added_at`         | `DateTimeField`             | Ordering of the playlist                                 |

Constraints:
- `UniqueConstraint` `unique_song_per_event` on `(event, provider, external_id)`. This is the
  duplicate guard: two requests at the same moment cannot both add the same song.
- `Index` `song_event_added_idx` on `(event, added_at)`, for the paginated list.
- `ordering = ["added_at", "id"]`

## DuetRequestModel

A singer's request to sing a song with its owner.

| Field          | Type                         | Notes                                              |
|----------------|------------------------------|----------------------------------------------------|
| `id`           | `UUIDField` (pk)             | Random                                             |
| `song`         | `ForeignKey` SongModel       | `CASCADE`, related name `duet_requests`            |
| `requester`    | `ForeignKey` ParticipantModel | `CASCADE`, related name `duet_requests`           |
| `status`       | `CharField(16)`              | `pending`, `accepted` or `declined`                |
| `created_at`   | `DateTimeField`              |                                                    |

Constraints:
- `UniqueConstraint` `unique_duet_per_song` on `(song, requester)`: one request per singer per song.

## PasswordResetRequestModel

A pending request from someone who forgot their password. It exists until an admin accepts or refuses it.

| Field        | Type                                       | Notes                                                    |
|--------------|--------------------------------------------|----------------------------------------------------------|
| `id`         | `UUIDField` (pk)                           |                                                          |
| `participant`| `OneToOneField(ParticipantModel, CASCADE)` | `related_name="reset_request"`. One pending request per account |
| `pseudo`     | `CharField(60)`                            | The pseudo as typed, shown to the admin                  |
| `email`      | `CharField(254)`                           | **PII**. The address as typed and normalised. Kept only while the request is pending |
| `language`   | `CharField(2)`: `fr`, `ja`                 | The language of the link email                           |
| `created_at` | `DateTimeField`                            | Shown to the admin, and the list is ordered by it        |

Why the address is stored at all: the admin decides from it, so it must be on the row until then. Accept
and refuse both delete the row, and so does deleting the participant.

## PasswordResetTokenModel

One reset link, kept as its hash only. A leaked table does not open an account.

| Field        | Type                                       | Notes                                                    |
|--------------|--------------------------------------------|----------------------------------------------------------|
| `id`         | `UUIDField` (pk)                           |                                                          |
| `participant`| `ForeignKey(ParticipantModel, CASCADE)`    | `related_name="reset_tokens"`                            |
| `token_hash` | `CharField(64)`, unique                    | SHA-256 of the token (`hash_reset_token`). The token itself is never stored |
| `created_at` | `DateTimeField`                            | Starts the 30-minute life of the link                    |
| `used_at`    | `DateTimeField`, null                      | Never written today: a confirmed link is deleted, not marked. Confirm still checks it |

Accepting a request replaces every link of that account, so at most one is live. Migrations `0009` and `0010`
add the two tables and the three reset columns on `ParticipantModel`. The counter is on the participant, not
on the request, so that deleting a request does not reset the limits.

## Retention

| Table or column                 | Kept until                                  | Removed by                  | Status            |
|---------------------------------|---------------------------------------------|-----------------------------|-------------------|
| `EventModel`                    | indefinitely                                | manual deletion (not built) | rows kept         |
| `ParticipantModel.fullname`     | 7 days after the event's `starts_at`        | purge job                   | **planned**; the name is not per event yet |
| `ParticipantModel.pseudo`       | kept, no longer personal once names are gone | n/a                        | kept              |
| Guests (`ParticipantModel` with `role = guest`) and their `ParticipationModel` rows | until the latest event they are linked to is over | `manage.py place_due_events`, after placement (`DeleteFinishedGuestsUseCase`) | each run after the event is over; the run's scheduler is not set up yet |
| `ParticipationModel` rows       | kept                                        | none yet                    | purge planned     |
| `BanModel` rows                 | until unbanned, or the event is deleted     | admin unban, event delete   | kept              |
| `SongModel` rows                | until the owner stops going, or the event is deleted | withdrawal, event delete | kept |
| `DuetRequestModel` rows         | until its song goes, or the event is deleted | withdrawal, event delete   | kept              |
| Encrypted weekly backups (every table) | 30 days                              | GitHub artifact expiry      | automatic         |
| `VerificationCodeModel` rows    | while the account is not verified. Once it is, 24 hours after `sent_at` | the next successful confirmation, by anyone | kept until then; no schedule |
| `PasswordResetRequestModel` rows, with the typed email | while pending | the admin's accept (after the link is sent) or refuse, or the account's deletion | deleted on decision |
| `PasswordResetTokenModel` rows | until the person confirms, or the next accept for the account. An expired, unused link stays until then | a successful confirm, or the next accept | no schedule |
| Reset counter on `ParticipantModel` | kept with the account | account deletion | kept |
| The email address a code went to | never stored                                | n/a                         | not kept          |

### Deleting a participant

An admin can delete a participant for good (`DELETE /api/admin/participants/<id>/`, see
[API.md](API.md)). No table or column was added: the deletion relies on `on_delete=CASCADE`.

| Removed row                                   | Through                                              |
|-----------------------------------------------|------------------------------------------------------|
| The `ParticipantModel` row and its auth user  | deleted directly                                     |
| Their `ParticipationModel` rows               | cascade from the participant                         |
| Their `BanModel` rows, global and per event   | cascade from the participant                         |
| Their `VerificationCodeModel` rows            | cascade from the participant                         |
| Their `SongModel` rows                        | cascade from the participant                         |
| `DuetRequestModel` rows on those songs        | cascade from the song                                |
| `DuetRequestModel` rows they made             | cascade from the requester                           |

- It runs in one transaction, so a failure leaves everything in place.
- Seats freed this way promote nobody from the waiting list, like the admin placement override.
- Refresh tokens are revoked before the delete.
- The delete removes `pseudo` and `fullname` with the row. Until the purge command exists, it is the only
  way a name leaves the database. Backups made before the delete still hold them for up to 30 days.

The purge is a management command run on a schedule. Adding a PII field without adding it to the
purge is a security finding. See [SECURITY.md](SECURITY.md).

**Open:** `fullname` belongs to the person, not to an event, so a purge after one night would
remove it for every night. The purge design has to decide this before it is built.

## Hosting

Dev and prod each have their own Neon project, on Postgres 18 in Frankfurt: `pykaraoke-dev` for dev,
`pykaraoke` for prod.
Neon's free plan does not expire, unlike Render's free Postgres, which is deleted after 30 days and a
14-day grace period.

- `neon link` records which project this folder uses in `.neon` (gitignored). It is linked to prod, so pass
  `--project-id` for dev. Use `--no-env-pull`: without it, `neon` writes the prod URL into `.env` and
  `make dev` runs on the live database.
- `DATABASE_URL` on each Render service is Neon's **direct** connection string (the "Connection pooling"
  toggle off), with `sslmode=require`. The container runs `migrate` with the same URL, and migrations
  need a direct connection.
- The database sleeps after 5 minutes idle, and the next query wakes it. `/health/` runs no query, so
  the calls that keep prod awake do not use up the 100 free compute hours a month.
- A new database is empty: `docker-entrypoint.sh` creates the tables on the first start. Give yourself
  the admin role from your computer: `DATABASE_URL='<neon url>' uv run python manage.py make_admin <pseudo>`.

## Backup and restore

`backup.yml` saves both databases every Sunday, encrypted, for 30 days. What it does step by step:
[CI-CD.md](CI-CD.md#backupyml).

### Set up, once

1. On each Neon database, as the role that runs the migrations, once the tables exist. The last two
   lines cover the tables of future migrations:

   ```sql
   CREATE ROLE backup_reader LOGIN PASSWORD '<generated>';
   GRANT USAGE ON SCHEMA public TO backup_reader;
   GRANT SELECT ON ALL TABLES IN SCHEMA public TO backup_reader;
   GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO backup_reader;
   ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO backup_reader;
   ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON SEQUENCES TO backup_reader;
   ```

2. `brew install age`, then `age-keygen`. Save the whole output in a password manager: GitHub never
   shows a secret again, and a restore from your computer needs the key.
3. In GitHub, create the environment `backup`, limit it to `master`, and add the three secrets listed
   in [CI-CD.md](CI-CD.md#backupyml).

### Get a backup and check it

```bash
gh run list --workflow backup.yml
gh run download <run-id> --name backup-prod --dir ~/pykaraoke-backups
cd ~/pykaraoke-backups
age --decrypt --identity age.key --output restore.dump pykaraoke-prod-<date>.dump.age
```

`age.key` holds the key from the password manager. Then, from the repository, restore into a new local
database and look at it:

```bash
make db-up
docker compose exec postgres createdb --username pykaraoke restore_check
docker compose exec -T postgres pg_restore --username pykaraoke --dbname restore_check \
  --no-owner --no-acl --single-transaction < ~/pykaraoke-backups/restore.dump
DATABASE_URL=postgres://pykaraoke:pykaraoke@localhost:5432/restore_check make dev
```

### Restore for real

Restore into a **new** database, so the old one stays as a way back.

1. Create an empty database in the Neon project.
2. From the repository, with `make db-up` running, restore with the container's `pg_restore`, which has the
   right version:

   ```bash
   docker compose exec -T postgres pg_restore --dbname '<its url>' \
     --no-owner --no-acl --single-transaction < ~/pykaraoke-backups/restore.dump
   ```

3. Set `DATABASE_URL` on the Render service to it and redeploy. `migrate` applies anything newer than the backup.
4. Delete again every person deleted since the backup, and change `JWT_SIGNING_KEY`, so refresh tokens
   revoked since then stay dead. Everyone signs in again.
5. Repeat the grants for `backup_reader` on the new database, and update its `BACKUP_DATABASE_URL_*` secret.
6. Delete `restore.dump` and `age.key` from your computer. The dump holds names and password hashes.

## Query expectations

The admin roster reads three things, and no more, whatever the number of participants (the
playlist has the same kind of fixed query count, see [API.md](API.md)):

| Read                              | Query                                       |
|-----------------------------------|---------------------------------------------|
| The event                         | one `get` by id                             |
| Participations of the event       | one filtered `select` ordered by `signed_up_at` |
| Names of the participants         | one `filter(id__in=...)`                    |

`tests/adapters/outbound/db/karaoke/repositories/test_participation_repository_impl.py` locks this in with
`django_assert_max_num_queries(3)`.

## See also

- Layer boundaries: [ARCHITECTURE.md](ARCHITECTURE.md)
- Routes and the rules they enforce: [API.md](API.md)
- Retention policy and PII rules: [SECURITY.md](SECURITY.md)
