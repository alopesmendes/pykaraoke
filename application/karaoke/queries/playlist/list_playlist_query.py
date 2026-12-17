import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ListPlaylistQuery:
    event_id: uuid.UUID
    participant_id: uuid.UUID
    now: datetime
    page: int = 1
    page_size: int = 20
