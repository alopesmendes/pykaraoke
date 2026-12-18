import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str


class TokenIssuer(ABC):
    @abstractmethod
    def issue(self, participant_id: uuid.UUID) -> TokenPair:
        """Create an access and refresh token for this participant."""

    @abstractmethod
    def revoke_all(self, participant_id: uuid.UUID) -> None:
        """Blacklist every outstanding refresh token of this participant."""
