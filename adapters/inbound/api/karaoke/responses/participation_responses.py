import uuid
from dataclasses import dataclass
from datetime import datetime

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class ParticipationResponse(ResponseBody):
    event_id: uuid.UUID
    intent: str
    placement: str
    invites: int
    signed_up_at: datetime


@dataclass(frozen=True)
class OwnParticipationResponse(ResponseBody):
    event_id: uuid.UUID
    intent: str
    placement: str
    invites: int
    signed_up_at: datetime
    place: str
    starts_at: datetime


@dataclass(frozen=True)
class RosterRowResponse(ResponseBody):
    participant_id: uuid.UUID
    pseudo: str
    fullname: str
    role: str
    intent: str
    placement: str
    invites: int
    signed_up_at: datetime


@dataclass(frozen=True)
class RosterResponse(ResponseBody):
    capacity: int
    seats_taken: int
    rows: list[RosterRowResponse]
