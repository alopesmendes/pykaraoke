from abc import ABC, abstractmethod

from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken


class PasswordResetTokenRepository(ABC):
    @abstractmethod
    def replace_for_participant(self, token: PasswordResetToken) -> None:
        """Save the link, after removing the account's earlier links, so only one is live."""
