import uuid
from abc import ABC, abstractclassmethod, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities import Ban, Event, Participant, Participation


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

    @abstractmethod
    def get_many(self, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Participant]:
        """Return the participants with these ids. Unknown ids are left out."""


class EventRepository(ABC):
    @abstractmethod
    def add(self, event: Event) -> None:
        """Save a new event."""

    @abstractmethod
    def delete(self, event_id: uuid.UUID) -> None:
        """Remove the event row. Its participations and bans are removed first, by the service."""

    @abstractmethod
    def lock(self, event_id: uuid.UUID) -> None:
        """Lock the event until the surrounding transaction ends, so seat counts stay exact.

        Must run inside a transaction. A backend without row locks may do nothing.
        """

    @abstractmethod
    def get(self, event_id: uuid.UUID) -> Event | None:
        """Return the event, or None if no event has this id."""

    @abstractmethod
    def list_all(self) -> list[Event]:
        """Return every event, oldest start first."""

    @abstractmethod
    def get_many(self, event_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Event]:
        """Return the events with these ids. Unknown ids are left out."""


class ParticipationRepository(ABC):
    @abstractmethod
    def add(self, participation: Participation) -> None:
        """Save a new participation. Raise AlreadySignedUp if the pair already exists."""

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
    def list_for_event(self, event_id: uuid.UUID) -> list[Participation]:
        """Return every participation in this event, in sign-up order."""

    @abstractmethod
    def list_for_participant(self, participant_id: uuid.UUID) -> list[Participation]:
        """Return every participation of this participant, in sign-up order."""

    @abstractmethod
    def last_before(self, participant_id: uuid.UUID, starts_at: datetime) -> Participation | None:
        """Return the participation in the latest event starting before `starts_at`, or None."""


class BanRepository(ABC):
    @abstractmethod
    def add(self, ban: Ban) -> None:
        """Save a ban. Raise AlreadyBanned if a ban with the same scope exists."""

    @abstractmethod
    def remove(self, participant_id: uuid.UUID, event_id: uuid.UUID | None) -> bool:
        """Remove the ban with this scope. Return False if there was none."""

    @abstractmethod
    def is_globally_banned(self, participant_id: uuid.UUID) -> bool:
        """True if the participant has a global ban."""

    @abstractmethod
    def is_banned_from(self, participant_id: uuid.UUID, event_id: uuid.UUID) -> bool:
        """True if the participant has a global ban or a ban on this event."""

    @abstractmethod
    def delete_for_event(self, event_id: uuid.UUID) -> None:
        """Remove the per-event bans of this event."""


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
