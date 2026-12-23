from adapters.inbound.api.karaoke.responses.verification_responses import (
    CodeIssuedResponse,
    VerificationStatusResponse,
)
from application.karaoke.results.accounts.issued_code_result import IssuedCode
from application.karaoke.results.accounts.verification_status_result import VerificationStatus
from domain.karaoke.entities.verification_channel_entity import VerificationChannel


def to_verification_status_response(
    status: VerificationStatus, channels: list[VerificationChannel]
) -> VerificationStatusResponse:
    return VerificationStatusResponse(
        channels=[channel.value for channel in channels],
        expires_at=status.expires_at,
        resend_at=status.resend_at,
        resends_left=status.resends_left,
    )


def to_code_issued_response(issued: IssuedCode) -> CodeIssuedResponse:
    """Neither the code nor the contact goes back to the caller."""
    return CodeIssuedResponse(
        expires_at=issued.expires_at,
        resend_at=issued.resend_at,
        resends_left=issued.resends_left,
    )
