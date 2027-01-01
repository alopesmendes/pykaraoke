import uuid
from abc import ABC, abstractmethod
from collections.abc import Iterable

from domain.karaoke.entities.event_entity import Event


class EventRepository(ABC):
    @abstractmethod
    def add(self, event: Event) -> None:
        """Save a new event."""

    @abstractmethod
    def delete(self, event_id: uuid.UUID) -> None:
        """Remove the event row. DeleteEventUseCase removes its participations and bans first."""

    @abstractmethod
    def update_capacity(self, event_id: uuid.UUID, capacity: int) -> None:
        """Save a new capacity for an existing event. Nothing else of the event changes."""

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
