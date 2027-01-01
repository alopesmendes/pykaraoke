"""A participant lists the events that are not over. A guest lists only their own events."""

import uuid

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.list_open_events_query import ListOpenEventsQuery
from application.karaoke.results.events.open_event_row_result import OpenEventRow
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.entities.participation_entity import Participation
from domain.karaoke.rules.event_rules import is_closed, seats_taken


class ListOpenEventsUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._participations = participations

    def execute(self, query: ListOpenEventsQuery) -> list[OpenEventRow]:
        """Two queries whatever the number of events: events, then every participation."""
        open_events = [e for e in self._events.list_all() if not is_closed(e, query.now)]
        if query.viewer_role is ParticipantRole.GUEST:
            open_events = self._linked_only(open_events, query.viewer_id)
        by_event: dict[uuid.UUID, list[Participation]] = {}
        for participation in self._participations.list_all():
            by_event.setdefault(participation.event_id, []).append(participation)
        return [
            OpenEventRow(event=e, seats_taken=seats_taken(by_event.get(e.id, [])))
            for e in open_events
        ]

    def _linked_only(self, open_events, viewer_id):
        if viewer_id is None:
            return []
        linked = {p.event_id for p in self._participations.list_for_participant(viewer_id)}
        return [e for e in open_events if e.id in linked]
