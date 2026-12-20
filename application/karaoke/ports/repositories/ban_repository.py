import uuid
from abc import ABC, abstractmethod
from collections.abc import Iterable

from domain.karaoke.entities.ban_entity import Ban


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

    @abstractmethod
    def list_for_participants(self, participant_ids: Iterable[uuid.UUID]) -> list[Ban]:
        """Return every ban, global or per event, of these participants, in one query."""

    @abstractmethod
    def list_all(self) -> list[Ban]:
        """Return every ban, global and per event, in one query."""
