import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class RequestDuetCommand:
    event_id: uuid.UUID
    song_id: uuid.UUID
    requester_id: uuid.UUID
    now: datetime
