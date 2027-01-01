import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class UpdateEventCapacityCommand:
    event_id: uuid.UUID
    capacity: int
    now: datetime
