import uuid
from abc import ABC, abstractmethod

from domain.karaoke.entities.song_entity import Song, SongProvider


class SongRepository(ABC):
    @abstractmethod
    def add(self, song: Song) -> None:
        """Save a song. Raise SongAlreadyAdded with the existing song's id if the event has it."""

    @abstractmethod
    def get(self, song_id: uuid.UUID) -> Song | None:
        """Return the song, or None."""

    @abstractmethod
    def update(self, song: Song) -> None:
        """Replace the stored song with the same id."""

    @abstractmethod
    def delete(self, song_id: uuid.UUID) -> None:
        """Remove the song."""

    @abstractmethod
    def find_by_external(
        self, event_id: uuid.UUID, provider: SongProvider, external_id: str
    ) -> Song | None:
        """Return the song with this provider and id in this event, or None."""

    @abstractmethod
    def list_for_owner(self, event_id: uuid.UUID, owner_id: uuid.UUID) -> list[Song]:
        """Return the owner's songs in this event, in the order they were added."""

    @abstractmethod
    def list_for_event(self, event_id: uuid.UUID) -> list[Song]:
        """Return every song in this event, in the order they were added."""

    @abstractmethod
    def list_for_participant(self, participant_id: uuid.UUID) -> list[Song]:
        """Return every song this participant added, across events."""

    @abstractmethod
    def list_page(self, event_id: uuid.UUID, *, limit: int, offset: int) -> list[Song]:
        """Return one page of the event's songs, in the order they were added."""

    @abstractmethod
    def count(self, event_id: uuid.UUID) -> int:
        """Return how many songs this event has."""

    @abstractmethod
    def delete_for_event(self, event_id: uuid.UUID) -> None:
        """Remove every song of this event."""
