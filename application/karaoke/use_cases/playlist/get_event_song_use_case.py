"""One song of an event."""

from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.queries.playlist.get_event_song_query import GetEventSongQuery
from domain.karaoke.entities.song_entity import Song
from domain.karaoke.exceptions.song_exceptions import SongNotFound


class GetEventSongUseCase:
    def __init__(self, songs: SongRepository):
        self._songs = songs

    def execute(self, query: GetEventSongQuery) -> Song:
        song = self._songs.get(query.song_id)
        if song is None or song.event_id != query.event_id:
            raise SongNotFound(str(query.song_id))
        return song
