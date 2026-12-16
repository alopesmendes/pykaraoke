"""A participant reads their own sign-up."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.use_cases.events.event_checks import require_open_event
from domain.karaoke.entities.participation_entity import Participation
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound


@dataclass(frozen=True)
class GetOwnParticipationQuery:
    event_id: uuid.UUID
    participant_id: uuid.UUID
    now: datetime


class GetOwnParticipationUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._participations = participations

    def execute(self, query: GetOwnParticipationQuery) -> Participation:
        require_open_event(self._events, query.event_id, query.now)
        participation = self._participations.get(query.event_id, query.participant_id)
        if participation is None:
            raise ParticipationNotFound(str(query.event_id))
        return participation
