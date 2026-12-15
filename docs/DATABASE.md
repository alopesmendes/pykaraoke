# Database

*The data model, its invariants, and how long each row is kept.*

Status: **events, participation and participants implemented** (Milestone 2). Song requests, the
purge job and the access links of the first design are not built.

## Entity relationships

```mermaid
erDiagram
  EVENT ||--o{ PARTICIPATION : "has"
  PARTICIPANT ||--o{ PARTICIPATION : "signs up to"
  PARTICIPANT ||--|| AUTH_USER : "signs in as"
  PARTICIPANT ||--o{ BAN : "is banned by"
  EVENT ||--o{ BAN : "scopes, when set"

  EVENT {
    uuid id PK
    string title
    string place
    datetime starts_at
    int capacity
    datetime signup_deadline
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

Constraints:
- `CheckConstraint` `event_capacity_min`: `capacity >= 1`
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

## Retention

| Table or column                 | Kept until                                  | Removed by                  | Status            |
|---------------------------------|---------------------------------------------|-----------------------------|-------------------|
| `EventModel`                    | indefinitely                                | manual deletion (not built) | rows kept         |
| `ParticipantModel.fullname`     | 7 days after the event's `starts_at`        | purge job                   | **planned**; the name is not per event yet |
| `ParticipantModel.pseudo`       | kept, no longer personal once names are gone | n/a                        | kept              |
| `ParticipationModel` rows       | kept                                        | none yet                    | purge planned     |
| `BanModel` rows                 | until unbanned, or the event is deleted     | admin unban, event delete   | kept              |

The purge is a management command run on a schedule. Adding a PII field without adding it to the
purge is a security finding. See [SECURITY.md](SECURITY.md).

**Open:** `fullname` belongs to the person, not to an event, so a purge after one night would
remove it for every night. The purge design has to decide this before it is built.

## Query expectations

The admin roster reads three things, and no more, whatever the number of participants:

| Read                              | Query                                       |
|-----------------------------------|---------------------------------------------|
| The event                         | one `get` by id                             |
| Participations of the event       | one filtered `select` ordered by `signed_up_at` |
| Names of the participants         | one `filter(id__in=...)`                    |

`tests/infrastructure/test_participation_repository.py` locks this in with
`django_assert_max_num_queries(3)`.

## See also

- Layer boundaries: [ARCHITECTURE.md](ARCHITECTURE.md)
- Routes and the rules they enforce: [API.md](API.md)
- Retention policy and PII rules: [SECURITY.md](SECURITY.md)
