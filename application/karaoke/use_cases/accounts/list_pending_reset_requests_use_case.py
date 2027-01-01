"""Admin reads the pending reset requests, oldest first, with the full name of each account."""

from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.password_reset_request_repository import (
    PasswordResetRequestRepository,
)
from application.karaoke.results.accounts.pending_reset_request_result import (
    PendingResetRequestResult,
)


class ListPendingResetRequestsUseCase:
    def __init__(
        self,
        requests: PasswordResetRequestRepository,
        participants: ParticipantRepository,
    ):
        self._requests = requests
        self._participants = participants

    def execute(self) -> list[PendingResetRequestResult]:
        pending = self._requests.list_pending()
        people = self._participants.get_many([request.participant_id for request in pending])
        rows = []
        for request in pending:
            person = people.get(request.participant_id)
            if person is None:
                continue
            rows.append(
                PendingResetRequestResult(
                    participant_id=request.participant_id,
                    pseudo=request.pseudo,
                    fullname=person.fullname,
                    email=request.email,
                    created_at=request.created_at,
                )
            )
        return rows
