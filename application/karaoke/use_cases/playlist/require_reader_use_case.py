"""Only going participants read the playlist and the budget. Anyone else gets 404."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.queries.playlist.require_reader_query import RequireReaderQuery
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound


class RequireReaderUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._participations = participations
        self._get_open_event = GetOpenEventUseCase(events)

    def execute(self, query: RequireReaderQuery) -> Event:
        event = self._get_open_event.execute(
            GetOpenEventQuery(event_id=query.event_id, now=query.now)
        )
        row = self._participations.get(query.event_id, query.participant_id)
        if row is None or row.intent is not Intent.GOING:
            raise ParticipationNotFound(str(query.event_id))
        return event
