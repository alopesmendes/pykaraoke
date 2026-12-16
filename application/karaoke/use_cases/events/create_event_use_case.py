"""Admin creates an event."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.event_repository import EventRepository
from domain.karaoke.entities.event_entity import DEFAULT_DURATION_MINUTES, Event
from domain.karaoke.rules.event_rules import check_event_schedule, default_signup_deadline


@dataclass(frozen=True)
class CreateEventCommand:
    title: str
    place: str
    starts_at: datetime
    capacity: int
    duration_minutes: int = DEFAULT_DURATION_MINUTES
    signup_deadline: datetime | None = None


class CreateEventUseCase:
    def __init__(self, events: EventRepository):
        self._events = events

    def execute(self, command: CreateEventCommand) -> Event:
        deadline = command.signup_deadline
        if deadline is None:
            deadline = default_signup_deadline(command.starts_at)
        check_event_schedule(
            capacity=command.capacity,
            starts_at=command.starts_at,
            signup_deadline=deadline,
            duration_minutes=command.duration_minutes,
        )
        event = Event(
            id=uuid.uuid4(),
            title=command.title,
            place=command.place,
            starts_at=command.starts_at,
            capacity=command.capacity,
            signup_deadline=deadline,
            duration_minutes=command.duration_minutes,
        )
        self._events.add(event)
        return event
