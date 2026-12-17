import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class UpdateSongCommand:
    event_id: uuid.UUID
    song_id: uuid.UUID
    owner_id: uuid.UUID
    now: datetime
    url: str | None = None
    duration_seconds: int | None = None
    title: str | None = None
