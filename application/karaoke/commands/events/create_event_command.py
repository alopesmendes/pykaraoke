from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class CreateEventCommand:
    """Every field but `now` may be left out: the use case applies the defaults."""

    now: datetime
    title: str | None = None
    place: str | None = None
    starts_at: datetime | None = None
    capacity: int | None = None
    duration_minutes: int | None = None
    signup_deadline: datetime | None = None
