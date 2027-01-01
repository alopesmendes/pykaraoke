import uuid
from dataclasses import dataclass
from datetime import datetime

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody
from domain.karaoke.entities.participant_entity import ParticipantRole


@dataclass(frozen=True)
class UserRowResponse(ResponseBody):
    id: uuid.UUID
    pseudo: str
    fullname: str
    created_at: datetime
    karaoke_count: int
    is_globally_banned: bool
    is_verified: bool
    role: ParticipantRole
    event_status: str | None


@dataclass(frozen=True)
class UsersPageResponse(ResponseBody):
    count: int
    page: int
    page_size: int
    results: list[UserRowResponse]


@dataclass(frozen=True)
class UserEventResponse(ResponseBody):
    event_id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    intent: str | None
    placement: str | None
    invites: int
    is_banned: bool


@dataclass(frozen=True)
class UserDetailResponse(ResponseBody):
    id: uuid.UUID
    pseudo: str
    fullname: str
    created_at: datetime
    is_staff: bool
    is_globally_banned: bool
    is_verified: bool
    events: list[UserEventResponse]
