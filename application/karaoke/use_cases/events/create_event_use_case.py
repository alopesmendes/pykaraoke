"""Admin creates an event."""

import uuid

from application.karaoke.commands.events.create_event_command import CreateEventCommand
from application.karaoke.ports.repositories.event_repository import EventRepository
from domain.karaoke.entities.event_entity import (
    DEFAULT_CAPACITY,
    DEFAULT_DURATION_MINUTES,
    DEFAULT_PLACE,
    DEFAULT_TITLE,
    Event,
)
from domain.karaoke.rules.event_rules import (
    check_new_event_capacity,
    check_new_event_duration,
    default_signup_deadline,
    next_event_start,
)


class CreateEventUseCase:
    def __init__(self, events: EventRepository):
        self._events = events

    def execute(self, command: CreateEventCommand) -> Event:
        starts_at = (
            next_event_start(command.now) if command.starts_at is None else command.starts_at
        )
        duration = (
            DEFAULT_DURATION_MINUTES
            if command.duration_minutes is None
            else command.duration_minutes
        )
        check_new_event_duration(duration)
        capacity = DEFAULT_CAPACITY if command.capacity is None else command.capacity
        check_new_event_capacity(capacity)
        deadline = command.signup_deadline
        if deadline is None:
            deadline = default_signup_deadline(starts_at)
        event = Event(
            id=uuid.uuid4(),
            title=DEFAULT_TITLE if command.title is None else command.title,
            place=DEFAULT_PLACE if command.place is None else command.place,
            starts_at=starts_at,
            capacity=capacity,
            signup_deadline=deadline,
            duration_minutes=duration,
        )
        self._events.add(event)
        return event
