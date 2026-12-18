from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.event_entity import DEFAULT_DURATION_MINUTES


@dataclass(frozen=True)
class CreateEventCommand:
    title: str
    place: str
    starts_at: datetime
    capacity: int
    duration_minutes: int = DEFAULT_DURATION_MINUTES
    signup_deadline: datetime | None = None
