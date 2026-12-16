"""A participant lists the events that are not over."""

from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.event_repository import EventRepository
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.rules.event_rules import is_closed


@dataclass(frozen=True)
class ListOpenEventsQuery:
    now: datetime


class ListOpenEventsUseCase:
    def __init__(self, events: EventRepository):
        self._events = events

    def execute(self, query: ListOpenEventsQuery) -> list[Event]:
        return [e for e in self._events.list_all() if not is_closed(e, query.now)]
