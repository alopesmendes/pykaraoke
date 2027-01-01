from adapters.outbound.db.karaoke.models.password_reset_token_model import (
    PasswordResetTokenModel,
)
from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken


def to_password_reset_token_entity(row: PasswordResetTokenModel) -> PasswordResetToken:
    return PasswordResetToken(
        participant_id=row.participant_id,
        token_hash=row.token_hash,
        created_at=row.created_at,
        used_at=row.used_at,
    )
