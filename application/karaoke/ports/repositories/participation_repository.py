import uuid
from abc import ABC, abstractmethod
from collections.abc import Iterable
from datetime import datetime

from domain.karaoke.entities.participation_entity import Participation


class ParticipationRepository(ABC):
    @abstractmethod
    def add(self, participation: Participation) -> None:
        """Save a new participation. Raise AlreadySignedUp if the pair already exists."""

    @abstractmethod
    def delete(self, participation_id: uuid.UUID) -> None:
        """Remove this one participation."""

    @abstractmethod
    def delete_for_event(self, event_id: uuid.UUID) -> None:
        """Remove every participation in this event."""

    @abstractmethod
    def update(self, participation: Participation) -> None:
        """Replace the stored participation with the same id."""

    @abstractmethod
    def get(self, event_id: uuid.UUID, participant_id: uuid.UUID) -> Participation | None:
        """Return the participant's participation in this event, or None."""

    @abstractmethod
    def get_by_response_id(self, event_id: uuid.UUID, response_id: str) -> Participation | None:
        """Return the participation that this form response created in this event, or None."""

    @abstractmethod
    def list_all(self) -> list[Participation]:
        """Return every participation of every event, in one query. Used for seat counts."""

    @abstractmethod
    def list_for_event(self, event_id: uuid.UUID) -> list[Participation]:
        """Return every participation in this event, in sign-up order."""

    @abstractmethod
    def list_for_participant(self, participant_id: uuid.UUID) -> list[Participation]:
        """Return every participation of this participant, in sign-up order."""

    @abstractmethod
    def last_before(self, participant_id: uuid.UUID, starts_at: datetime) -> Participation | None:
        """Return the participation in the latest event starting before `starts_at`, or None."""

    @abstractmethod
    def count_karaokes(self, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, int]:
        """Return how many karaokes each participant is going to, in one query.

        A karaoke counts when `counts_as_karaoke` says so. Participants with none are left out.
        """
