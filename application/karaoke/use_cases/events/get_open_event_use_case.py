"""A participant reads one event that is not over."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.use_cases.events.event_checks import require_open_event
from domain.karaoke.entities.event_entity import Event


class GetOpenEventUseCase:
    def __init__(self, events: EventRepository):
        self._events = events

    def execute(self, query: GetOpenEventQuery) -> Event:
        return require_open_event(self._events, query.event_id, query.now)
