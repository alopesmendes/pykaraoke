"""A singer removes one of their songs."""

from application.karaoke.commands.playlist.delete_song_command import DeleteSongCommand
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.queries.playlist.get_own_song_query import GetOwnSongQuery
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from application.karaoke.use_cases.playlist.get_own_song_use_case import GetOwnSongUseCase


class DeleteSongUseCase:
    def __init__(
        self, events: EventRepository, songs: SongRepository, duets: DuetRequestRepository
    ):
        self._songs = songs
        self._duets = duets
        self._get_own_song = GetOwnSongUseCase(songs)
        self._get_open_event = GetOpenEventUseCase(events)

    def execute(self, command: DeleteSongCommand) -> None:
        self._get_open_event.execute(GetOpenEventQuery(event_id=command.event_id, now=command.now))
        song = self._get_own_song.execute(
            GetOwnSongQuery(
                event_id=command.event_id, song_id=command.song_id, owner_id=command.owner_id
            )
        )
        self._duets.delete_for_songs([song.id])
        self._songs.delete(song.id)
