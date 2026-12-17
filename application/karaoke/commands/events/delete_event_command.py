import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DeleteEventCommand:
    event_id: uuid.UUID
    now: datetime
