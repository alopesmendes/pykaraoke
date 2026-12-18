import uuid
from dataclasses import dataclass

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class DuetResponse(ResponseBody):
    id: uuid.UUID
    song_id: uuid.UUID
    status: str


@dataclass(frozen=True)
class DuetInboxItemResponse(ResponseBody):
    id: uuid.UUID
    song_id: uuid.UUID
    song_title: str
    requester_pseudo: str
    status: str
