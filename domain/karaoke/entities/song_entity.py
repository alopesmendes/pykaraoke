import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class SongProvider(StrEnum):
    YOUTUBE = "youtube"
    SPOTIFY = "spotify"


@dataclass(frozen=True)
class Song:
    """A song in an event's playlist, owned by the participant who added it."""

    id: uuid.UUID
    event_id: uuid.UUID
    owner_id: uuid.UUID
    provider: SongProvider
    external_id: str
    url: str
    title: str
    duration_seconds: int
    added_at: datetime
