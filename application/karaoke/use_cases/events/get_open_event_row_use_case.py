"""One event that is not over, with the seats its participants take."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.results.events.open_event_row_result import OpenEventRow
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from domain.karaoke.rules.event_rules import seats_taken


class GetOpenEventRowUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._get_open_event = GetOpenEventUseCase(events)
        self._participations = participations

    def execute(self, query: GetOpenEventQuery) -> OpenEventRow:
        event = self._get_open_event.execute(query)
        rows = self._participations.list_for_event(event.id)
        return OpenEventRow(event=event, seats_taken=seats_taken(rows))
