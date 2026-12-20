# Database

*The data model, its invariants, and how long each row is kept.*

Status: **events, participation, participants and the playlist implemented** (Milestones 2 and 3).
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
the password hash and the admin flag, so the admin role lives on the auth side, not on
`PARTICIPANT`.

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

Constraints:
- `UniqueConstraint(Lower("pseudo"), name="unique_pseudo_ci")`: one pseudo per person, whatever its case.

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

Constraints:
- `UniqueConstraint(fields=["event", "participant"], name="unique_participation_per_event")`: one
  signed-up row per person per event.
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

Priority at the deadline: tier A (first time, or the last signed-up event ended `waiting` or
`refused`) before tier B (the last signed-up event ended `accepted`). The previous participation is
read with `last_before`, which uses the latest earlier event the person signed up to.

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

## Retention

| Table or column                 | Kept until                                  | Removed by                  | Status            |
|---------------------------------|---------------------------------------------|-----------------------------|-------------------|
| `EventModel`                    | indefinitely                                | manual deletion (not built) | rows kept         |
| `ParticipantModel.fullname`     | 7 days after the event's `starts_at`        | purge job                   | **planned**; the name is not per event yet |
| `ParticipantModel.pseudo`       | kept, no longer personal once names are gone | n/a                        | kept              |
| `ParticipationModel` rows       | kept                                        | none yet                    | purge planned     |
| `BanModel` rows                 | until unbanned, or the event is deleted     | admin unban, event delete   | kept              |
| `SongModel` rows                | until the owner stops going, or the event is deleted | withdrawal, event delete | kept |
| `DuetRequestModel` rows         | until its song goes, or the event is deleted | withdrawal, event delete   | kept              |

### Deleting a participant

An admin can delete a participant for good (`DELETE /api/admin/participants/<id>/`, see
[API.md](API.md)). No table or column was added: the deletion relies on `on_delete=CASCADE`.

| Removed row                                   | Through                                              |
|-----------------------------------------------|------------------------------------------------------|
| The `ParticipantModel` row and its auth user  | deleted directly                                     |
| Their `ParticipationModel` rows               | cascade from the participant                         |
| Their `BanModel` rows, global and per event   | cascade from the participant                         |
| Their `SongModel` rows                        | cascade from the participant                         |
| `DuetRequestModel` rows on those songs        | cascade from the song                                |
| `DuetRequestModel` rows they made             | cascade from the requester                           |

- It runs in one transaction, so a failure leaves everything in place.
- Seats freed this way promote nobody from the waiting list, like the admin placement override.
- Refresh tokens are revoked before the delete.
- The delete removes `pseudo` and `fullname` with the row. Until the purge command exists, it is the only
  way a name leaves the database.

The purge is a management command run on a schedule. Adding a PII field without adding it to the
purge is a security finding. See [SECURITY.md](SECURITY.md).

**Open:** `fullname` belongs to the person, not to an event, so a purge after one night would
remove it for every night. The purge design has to decide this before it is built.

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
