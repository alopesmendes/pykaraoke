import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.exceptions.event_exceptions import InvalidEvent

DEFAULT_TITLE = "Karaoke"
DEFAULT_PLACE = "https://maps.app.goo.gl/fWY4x1zcAJsrZrFH6"
DEFAULT_CAPACITY = 12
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

    def __post_init__(self) -> None:
        if self.capacity < 1:
            raise InvalidEvent("capacity must be at least 1")
        if self.duration_minutes < 1:
            raise InvalidEvent("duration must be at least 1 minute")
        if self.signup_deadline > self.starts_at:
            raise InvalidEvent("the sign-up deadline cannot be after the event starts")
