import uuid
from dataclasses import dataclass
from datetime import datetime

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class ProfileResponse(ResponseBody):
    pseudo: str
    fullname: str
    is_staff: bool
    is_verified: bool
    role: str


@dataclass(frozen=True)
class HistoryResponse(ResponseBody):
    id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    placement: str
    intent: str


@dataclass(frozen=True)
class AdminHistoryResponse(ResponseBody):
    event_id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    placement: str
    intent: str
    invites: int
