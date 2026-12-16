from abc import ABC, abstractmethod
from dataclasses import dataclass

from domain.karaoke.entities.song_entity import SongProvider


@dataclass(frozen=True)
class SongMetadata:
    title: str
    duration_seconds: int


class SongMetadataGateway(ABC):
    @abstractmethod
    def fetch(self, provider: SongProvider, external_id: str) -> SongMetadata:
        """Return the title and length of the track.

        Raise SongLookupFailed if the service is not configured, is down, or does not know the id.
        """
