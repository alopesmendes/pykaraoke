import uuid

from django.db import transaction

from adapters.outbound.db.karaoke.mappers.password_reset_token_mapper import (
    to_password_reset_token_entity,
)
from adapters.outbound.db.karaoke.models.password_reset_token_model import (
    PasswordResetTokenModel,
)
from application.karaoke.ports.repositories.password_reset_token_repository import (
    PasswordResetTokenRepository,
)
from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken


class PasswordResetTokenRepositoryImpl(PasswordResetTokenRepository):
    def replace_for_participant(self, token: PasswordResetToken) -> None:
        # Delete and insert together, so an account never has no live link in between.
        with transaction.atomic():
            PasswordResetTokenModel.objects.filter(participant_id=token.participant_id).delete()
            PasswordResetTokenModel.objects.create(
                participant_id=token.participant_id,
                token_hash=token.token_hash,
                created_at=token.created_at,
                used_at=token.used_at,
            )

    def get_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        row = PasswordResetTokenModel.objects.filter(token_hash=token_hash).first()
        if row is None:
            return None
        return to_password_reset_token_entity(row)

    def delete_for_participant(self, participant_id: uuid.UUID) -> None:
        PasswordResetTokenModel.objects.filter(participant_id=participant_id).delete()
