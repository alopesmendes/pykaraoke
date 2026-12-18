import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AddSongCommand:
    event_id: uuid.UUID
    owner_id: uuid.UUID
    url: str
    now: datetime
    duration_seconds: int | None = None
    title: str | None = None
