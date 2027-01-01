from adapters.inbound.api.karaoke.responses.password_reset_responses import (
    PendingResetRequestResponse,
)
from application.karaoke.results.accounts.pending_reset_request_result import (
    PendingResetRequestResult,
)


def to_pending_reset_request_response(
    result: PendingResetRequestResult,
) -> PendingResetRequestResponse:
    return PendingResetRequestResponse(
        participant_id=result.participant_id,
        pseudo=result.pseudo,
        fullname=result.fullname,
        email=result.email,
        created_at=result.created_at,
    )
