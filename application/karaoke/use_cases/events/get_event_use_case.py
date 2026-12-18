"""One event, open or closed."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.queries.events.get_event_query import GetEventQuery
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.exceptions.event_exceptions import EventNotFound


class GetEventUseCase:
    def __init__(self, events: EventRepository):
        self._events = events

    def execute(self, query: GetEventQuery) -> Event:
        event = self._events.get(query.event_id)
        if event is None:
            raise EventNotFound(str(query.event_id))
        return event
