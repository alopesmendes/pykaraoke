import uuid
from abc import ABC, abstractmethod
from collections.abc import Iterable

from domain.karaoke.entities.duet_request_entity import DuetRequest


class DuetRequestRepository(ABC):
    @abstractmethod
    def add(self, request: DuetRequest) -> None:
        """Save a duet request. Raise DuetAlreadyRequested if this singer already asked."""

    @abstractmethod
    def get(self, request_id: uuid.UUID) -> DuetRequest | None:
        """Return the duet request, or None."""

    @abstractmethod
    def update(self, request: DuetRequest) -> None:
        """Replace the stored duet request with the same id."""

    @abstractmethod
    def list_for_songs(self, song_ids: Iterable[uuid.UUID]) -> list[DuetRequest]:
        """Return every duet request on these songs."""

    @abstractmethod
    def delete_for_songs(self, song_ids: Iterable[uuid.UUID]) -> None:
        """Remove every duet request on these songs."""

    @abstractmethod
    def delete_by_requester(self, requester_id: uuid.UUID, song_ids: Iterable[uuid.UUID]) -> None:
        """Remove the requester's own duet requests on these songs, whoever owns them."""
