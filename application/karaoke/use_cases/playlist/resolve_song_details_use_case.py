"""The lookup first. A length typed by the singer is used only when the lookup fails."""

from application.karaoke.ports.gateways.song_metadata_gateway import (
    SongMetadata,
    SongMetadataGateway,
)
from application.karaoke.queries.playlist.resolve_song_details_query import ResolveSongDetailsQuery
from domain.karaoke.exceptions.song_exceptions import DurationRequired, SongLookupFailed
from domain.karaoke.rules.playlist_rules import check_manual_duration


class ResolveSongDetailsUseCase:
    def __init__(self, metadata: SongMetadataGateway):
        self._metadata = metadata

    def execute(self, query: ResolveSongDetailsQuery) -> SongMetadata:
        try:
            return self._metadata.fetch(query.provider, query.external_id)
        except SongLookupFailed as exc:
            if query.duration_seconds is None:
                raise DurationRequired(query.external_id) from exc
        check_manual_duration(query.duration_seconds)
        title = (query.title or "").strip() or query.external_id
        return SongMetadata(title=title, duration_seconds=query.duration_seconds)
