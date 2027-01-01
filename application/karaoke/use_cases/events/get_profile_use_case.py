"""Who the caller is."""

from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.queries.events.get_profile_query import GetProfileQuery
from application.karaoke.results.events.profile_result import Profile
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound


class GetProfileUseCase:
    def __init__(self, participants: ParticipantRepository):
        self._participants = participants

    def execute(self, query: GetProfileQuery) -> Profile:
        person = self._participants.get_many([query.participant_id]).get(query.participant_id)
        if person is None:
            raise ParticipantNotFound(str(query.participant_id))
        return Profile(
            pseudo=person.pseudo,
            fullname=person.fullname,
            is_staff=query.is_staff,
            is_verified=person.verified_at is not None,
            role=person.role,
        )
