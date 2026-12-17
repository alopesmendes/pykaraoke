import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DeleteSongCommand:
    event_id: uuid.UUID
    song_id: uuid.UUID
    owner_id: uuid.UUID
    now: datetime
