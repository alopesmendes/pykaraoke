import uuid
from abc import ABC, abstractmethod

from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken


class PasswordResetTokenRepository(ABC):
    @abstractmethod
    def replace_for_participant(self, token: PasswordResetToken) -> None:
        """Save the link, after removing the account's earlier links, so only one is live."""

    @abstractmethod
    def get_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        """Return the link with this hash, or None if there is no such link."""

    @abstractmethod
    def delete_for_participant(self, participant_id: uuid.UUID) -> None:
        """Remove every link of the account. Nothing is left if there were none."""
