import uuid

from application.karaoke.ports.repositories.password_reset_token_repository import (
    PasswordResetTokenRepository,
)
from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken


class FakePasswordResetTokenRepository(PasswordResetTokenRepository):
    def __init__(self):
        self._tokens: dict[uuid.UUID, list[PasswordResetToken]] = {}

    def replace_for_participant(self, token: PasswordResetToken) -> None:
        self._tokens[token.participant_id] = [token]

    def tokens_for(self, participant_id: uuid.UUID) -> list[PasswordResetToken]:
        """Test helper: not on the port. The links the account holds."""
        return list(self._tokens.get(participant_id, []))
