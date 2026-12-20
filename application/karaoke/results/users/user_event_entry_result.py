import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.participation_entity import Intent, Placement


@dataclass(frozen=True)
class UserEventEntry:
    """One event in a user's detail. `intent` and `placement` are None for a ban without sign-up."""

    event_id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    intent: Intent | None
    placement: Placement | None
    invites: int
    is_banned: bool
