import uuid
from dataclasses import dataclass
from datetime import datetime

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class EventResponse(ResponseBody):
    id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    capacity: int
    signup_deadline: datetime
    duration_minutes: int


@dataclass(frozen=True)
class OpenEventResponse(EventResponse):
    seats_taken: int


@dataclass(frozen=True)
class AdminEventResponse(ResponseBody):
    id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    capacity: int
    signup_deadline: datetime
    duration_minutes: int
    is_closed: bool
    seats_taken: int
