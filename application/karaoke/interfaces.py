import uuid
from abc import ABC, abstractclassmethod
from dataclasses import dataclass

from domain.karaoke.entities import Participant


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str


class ParticipantRepository(ABC):
    @abstractclassmethod
    def add_with_password(cls, participant: Participant, password_hash: str) -> None:
        """Save the participant with its password hash, or neither.

        Raise PseudoTaken if the pseudo exists, whatever its case.
        """

    @abstractclassmethod
    def find_by_pseudo(cls, pseudo: str) -> tuple[Participant, str] | None:
        """Match the pseudo whatever its case.

        Return the participant and its stored password hash, or None.
        """


class PasswordHasher(ABC):
    @abstractclassmethod
    def hash(cls, password: str) -> str:
        """Return a salted, slow hash of the password. Two calls give two different hashes."""

    @abstractclassmethod
    def verify(cls, password: str, password_hash: str) -> bool:
        """Return True if the password matches the stored hash."""


class TokenIssuer(ABC):
    @abstractclassmethod
    def issue(cls, participant_id: uuid.UUID) -> TokenPair:
        """Create an access and refresh token for this participant."""

    @abstractclassmethod
    def revoke_all(cls, participant_id: uuid.UUID) -> None:
        """Blacklist every outstanding refresh token of this participant."""
