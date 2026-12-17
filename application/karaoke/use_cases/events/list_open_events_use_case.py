"""A participant lists the events that are not over."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.queries.events.list_open_events_query import ListOpenEventsQuery
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.rules.event_rules import is_closed


class ListOpenEventsUseCase:
    def __init__(self, events: EventRepository):
        self._events = events

    def execute(self, query: ListOpenEventsQuery) -> list[Event]:
        return [e for e in self._events.list_all() if not is_closed(e, query.now)]
