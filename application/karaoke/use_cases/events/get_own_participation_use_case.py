"""A participant reads their own sign-up."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.queries.events.get_own_participation_query import GetOwnParticipationQuery
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from domain.karaoke.entities.participation_entity import Participation
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound


class GetOwnParticipationUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._participations = participations
        self._get_open_event = GetOpenEventUseCase(events)

    def execute(self, query: GetOwnParticipationQuery) -> Participation:
        self._get_open_event.execute(GetOpenEventQuery(event_id=query.event_id, now=query.now))
        participation = self._participations.get(query.event_id, query.participant_id)
        if participation is None:
            raise ParticipationNotFound(str(query.event_id))
        return participation
