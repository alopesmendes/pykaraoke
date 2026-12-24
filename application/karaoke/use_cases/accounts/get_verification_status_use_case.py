"""What the verification page needs after a reload: is a code live, and re-sends left."""

from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.verification_code_repository import (
    VerificationCodeRepository,
)
from application.karaoke.queries.accounts.get_verification_status_query import (
    GetVerificationStatusQuery,
)
from application.karaoke.results.accounts.verification_status_result import VerificationStatus
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from domain.karaoke.rules.verification_rules import (
    CODE_LIFETIME,
    RESEND_WAIT,
    is_expired,
    resends_left,
)


class GetVerificationStatusUseCase:
    def __init__(self, participants: ParticipantRepository, codes: VerificationCodeRepository):
        self._participants = participants
        self._codes = codes

    def execute(self, query: GetVerificationStatusQuery) -> VerificationStatus:
        if query.participant_id not in self._participants.get_many([query.participant_id]):
            raise ParticipantNotFound(str(query.participant_id))
        issued = self._codes.list_for(query.participant_id)
        # Only the newest code counts: sending a new code replaces the old one.
        live = bool(issued) and not is_expired(issued[-1], query.now)
        return VerificationStatus(
            expires_at=issued[-1].sent_at + CODE_LIFETIME if live else None,
            resend_at=issued[-1].sent_at + RESEND_WAIT if live else None,
            resends_left=resends_left(len(issued)),
        )
