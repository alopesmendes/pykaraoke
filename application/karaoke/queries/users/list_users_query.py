import uuid
from dataclasses import dataclass

from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.rules.user_rules import UserStatusFilter


@dataclass(frozen=True)
class ListUsersQuery:
    page: int = 1
    page_size: int = 20
    status: UserStatusFilter | None = None
    event_id: uuid.UUID | None = None
    search: str = ""
    role: ParticipantRole | None = None
