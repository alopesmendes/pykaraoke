"""One event that is not over."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.queries.events.get_event_query import GetEventQuery
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.use_cases.events.get_event_use_case import GetEventUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.exceptions.event_exceptions import EventClosed
from domain.karaoke.rules.event_rules import is_closed


class GetOpenEventUseCase:
    def __init__(self, events: EventRepository):
        self._get_event = GetEventUseCase(events)

    def execute(self, query: GetOpenEventQuery) -> Event:
        event = self._get_event.execute(GetEventQuery(event_id=query.event_id))
        if is_closed(event, query.now):
            raise EventClosed(str(query.event_id))
        return event
