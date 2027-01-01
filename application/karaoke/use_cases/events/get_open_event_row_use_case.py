"""One event that is not over, with the seats its participants take."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.results.events.open_event_row_result import OpenEventRow
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.exceptions.event_exceptions import EventNotFound
from domain.karaoke.rules.event_rules import seats_taken


class GetOpenEventRowUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._get_open_event = GetOpenEventUseCase(events)
        self._participations = participations

    def execute(self, query: GetOpenEventQuery) -> OpenEventRow:
        event = self._get_open_event.execute(query)
        is_guest = query.viewer_role is ParticipantRole.GUEST
        if is_guest and self._participations.get(event.id, query.viewer_id) is None:
            raise EventNotFound(str(event.id))
        rows = self._participations.list_for_event(event.id)
        return OpenEventRow(event=event, seats_taken=seats_taken(rows))
