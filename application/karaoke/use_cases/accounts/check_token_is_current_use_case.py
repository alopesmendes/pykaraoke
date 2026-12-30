"""Used on every request, so a role change takes effect without waiting for the token to expire."""

from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.queries.accounts.check_token_is_current_query import (
    CheckTokenIsCurrentQuery,
)


class CheckTokenIsCurrentUseCase:
    def __init__(self, participants: ParticipantRepository):
        self._participants = participants

    def execute(self, query: CheckTokenIsCurrentQuery) -> bool:
        state = self._participants.get_token_state(query.participant_id)
        if state is None:
            return False
        role, token_version = state
        return query.role == role and query.token_version == token_version
