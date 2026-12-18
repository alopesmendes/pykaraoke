"""One song of an event, for its owner only."""

from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.queries.playlist.get_event_song_query import GetEventSongQuery
from application.karaoke.queries.playlist.get_own_song_query import GetOwnSongQuery
from application.karaoke.use_cases.playlist.get_event_song_use_case import GetEventSongUseCase
from domain.karaoke.entities.song_entity import Song
from domain.karaoke.exceptions.song_exceptions import NotSongOwner


class GetOwnSongUseCase:
    def __init__(self, songs: SongRepository):
        self._get_event_song = GetEventSongUseCase(songs)

    def execute(self, query: GetOwnSongQuery) -> Song:
        song = self._get_event_song.execute(
            GetEventSongQuery(event_id=query.event_id, song_id=query.song_id)
        )
        if song.owner_id != query.owner_id:
            raise NotSongOwner(str(query.song_id))
        return song
