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

    def get_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        for links in self._tokens.values():
            for link in links:
                if link.token_hash == token_hash:
                    return link
        return None

    def delete_for_participant(self, participant_id: uuid.UUID) -> None:
        self._tokens.pop(participant_id, None)

    def tokens_for(self, participant_id: uuid.UUID) -> list[PasswordResetToken]:
        """Test helper: not on the port. The links the account holds."""
        return list(self._tokens.get(participant_id, []))
