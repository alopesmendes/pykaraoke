"""Admin lists every event, closed ones included."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Participation
from domain.karaoke.rules.event_rules import is_closed, seats_taken


@dataclass(frozen=True)
class ListAllEventsQuery:
    now: datetime


@dataclass(frozen=True)
class AdminEventRow:
    event: Event
    is_closed: bool
    seats_taken: int


class ListAllEventsUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._participations = participations

    def execute(self, query: ListAllEventsQuery) -> list[AdminEventRow]:
        """Two queries whatever the number of events: events, then every participation."""
        by_event: dict[uuid.UUID, list[Participation]] = {}
        for participation in self._participations.list_all():
            by_event.setdefault(participation.event_id, []).append(participation)
        return [
            AdminEventRow(
                event=e,
                is_closed=is_closed(e, query.now),
                seats_taken=seats_taken(by_event.get(e.id, [])),
            )
            for e in self._events.list_all()
        ]
