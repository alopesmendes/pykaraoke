from abc import ABC, abstractmethod

from domain.karaoke.entities.password_reset_request_entity import PasswordResetRequest


class PasswordResetRequestRepository(ABC):
    @abstractmethod
    def replace_pending(self, request: PasswordResetRequest) -> None:
        """Save the account's pending request, replacing the one it had, if any."""

    @abstractmethod
    def list_pending(self) -> list[PasswordResetRequest]:
        """Return every pending request, oldest first."""
