import uuid
from dataclasses import dataclass
from datetime import datetime

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class SongSummaryResponse(ResponseBody):
    id: uuid.UUID
    url: str
    provider: str
    title: str
    duration_seconds: int
    added_at: datetime


@dataclass(frozen=True)
class SongResponse(ResponseBody):
    id: uuid.UUID
    url: str
    provider: str
    title: str
    duration_seconds: int
    owner_pseudo: str
    is_mine: bool
    added_at: datetime
    co_singers: list[str]


@dataclass(frozen=True)
class PlaylistPageResponse(ResponseBody):
    count: int
    page: int
    page_size: int
    results: list[SongResponse]


@dataclass(frozen=True)
class BudgetResponse(ResponseBody):
    event_seconds: int
    singers: int
    share_seconds: int
    approx_songs: int
    used_seconds: int
    remaining_share_seconds: int
    event_remaining_seconds: int
