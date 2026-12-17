"""Every event a participant signed up to."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_participant_history_query import (
    GetParticipantHistoryQuery,
)
from domain.karaoke.entities.participation_entity import Intent, Placement


@dataclass(frozen=True)
class HistoryEntry:
    event_id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    intent: Intent
    placement: Placement
    invites: int


class GetParticipantHistoryUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._participations = participations

    def execute(self, query: GetParticipantHistoryQuery) -> list[HistoryEntry]:
        rows = self._participations.list_for_participant(query.participant_id)
        known = self._events.get_many(p.event_id for p in rows)
        return [
            HistoryEntry(
                event_id=p.event_id,
                title=known[p.event_id].title,
                place=known[p.event_id].place,
                starts_at=known[p.event_id].starts_at,
                intent=p.intent,
                placement=p.placement,
                invites=p.invites,
            )
            for p in rows
            if p.event_id in known
        ]
