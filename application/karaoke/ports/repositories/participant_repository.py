import uuid
from abc import ABC, abstractmethod
from collections.abc import Iterable

from domain.karaoke.entities.participant_entity import Participant


class ParticipantRepository(ABC):
    @abstractmethod
    def add_with_password(self, participant: Participant, password_hash: str) -> None:
        """Save the participant with its password hash, or neither.

        Raise PseudoTaken if the pseudo exists, whatever its case.
        """

    @abstractmethod
    def find_by_pseudo(self, pseudo: str) -> tuple[Participant, str] | None:
        """Match the pseudo whatever its case.

        Return the participant and its stored password hash, or None.
        """

    @abstractmethod
    def get_many(self, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Participant]:
        """Return the participants with these ids. Unknown ids are left out."""

    @abstractmethod
    def grant_staff(self, pseudo: str) -> bool:
        """Give the participant the admin role. Match the pseudo whatever its case.

        Return False if no participant has this pseudo.
        """
