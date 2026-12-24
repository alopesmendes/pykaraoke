"""Used on every participant request, so an unverified account reaches only verification."""

from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.queries.accounts.check_account_verified_query import (
    CheckAccountVerifiedQuery,
)
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound


class CheckAccountVerifiedUseCase:
    def __init__(self, participants: ParticipantRepository):
        self._participants = participants

    def execute(self, query: CheckAccountVerifiedQuery) -> bool:
        person = self._participants.get_many([query.participant_id]).get(query.participant_id)
        if person is None:
            raise ParticipantNotFound(str(query.participant_id))
        return person.verified_at is not None
