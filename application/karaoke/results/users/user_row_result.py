import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.rules.user_rules import UserEventStatus


@dataclass(frozen=True)
class UserRow:
    id: uuid.UUID
    pseudo: str
    fullname: str
    created_at: datetime
    karaoke_count: int
    is_globally_banned: bool
    is_verified: bool
    role: ParticipantRole
    event_status: UserEventStatus | None = None
