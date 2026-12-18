"""Only going participants read the playlist and the budget. Anyone else gets 404."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.playlist.require_reader_query import RequireReaderQuery
from application.karaoke.use_cases.events.event_checks import require_open_event
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound


class RequireReaderUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._participations = participations

    def execute(self, query: RequireReaderQuery) -> Event:
        event = require_open_event(self._events, query.event_id, query.now)
        row = self._participations.get(query.event_id, query.participant_id)
        if row is None or row.intent is not Intent.GOING:
            raise ParticipationNotFound(str(query.event_id))
        return event
