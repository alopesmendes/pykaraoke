import uuid
from dataclasses import dataclass
from datetime import datetime

DEFAULT_DURATION_MINUTES = 180


@dataclass(frozen=True)
class Event:
    id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    capacity: int
    signup_deadline: datetime
    duration_minutes: int = DEFAULT_DURATION_MINUTES
