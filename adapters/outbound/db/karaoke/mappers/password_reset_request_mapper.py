from adapters.outbound.db.karaoke.models.password_reset_request_model import (
    PasswordResetRequestModel,
)
from domain.karaoke.entities.password_reset_request_entity import PasswordResetRequest


def to_password_reset_request_entity(row: PasswordResetRequestModel) -> PasswordResetRequest:
    return PasswordResetRequest(
        participant_id=row.participant_id,
        pseudo=row.pseudo,
        email=row.email,
        language=row.language,
        created_at=row.created_at,
    )
