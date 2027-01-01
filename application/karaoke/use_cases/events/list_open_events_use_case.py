"""A participant lists the events that are not over. A guest lists only their own events."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.list_open_events_query import ListOpenEventsQuery
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.rules.event_rules import is_closed


class ListOpenEventsUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._participations = participations

    def execute(self, query: ListOpenEventsQuery) -> list[Event]:
        open_events = [e for e in self._events.list_all() if not is_closed(e, query.now)]
        if query.viewer_role is not ParticipantRole.GUEST:
            return open_events
        if query.viewer_id is None:
            return []
        linked = {p.event_id for p in self._participations.list_for_participant(query.viewer_id)}
        return [e for e in open_events if e.id in linked]
