from application.karaoke.ports.gateways.song_metadata_gateway import (
    SongMetadata,
    SongMetadataGateway,
)
from domain.karaoke.entities.song_entity import SongProvider
from domain.karaoke.exceptions.song_exceptions import SongLookupFailed


class FakeSongMetadataGateway(SongMetadataGateway):
    """Knows the tracks it was given. Anything else fails, as an unconfigured service does."""

    def __init__(self):
        self.tracks: dict[tuple[SongProvider, str], SongMetadata] = {}
        self.calls: list[tuple[SongProvider, str]] = []

    def fetch(self, provider, external_id):
        self.calls.append((provider, external_id))
        if (provider, external_id) not in self.tracks:
            raise SongLookupFailed(external_id)
        return self.tracks[(provider, external_id)]
