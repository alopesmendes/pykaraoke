"""Remove every song and duet request of an event. Used when the event is deleted."""

from application.karaoke.commands.playlist.remove_playlist_command import RemovePlaylistCommand
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.song_repository import SongRepository


class RemovePlaylistUseCase:
    def __init__(self, songs: SongRepository, duets: DuetRequestRepository):
        self._songs = songs
        self._duets = duets

    def execute(self, command: RemovePlaylistCommand) -> None:
        everything = self._songs.list_for_event(command.event_id)
        self._duets.delete_for_songs([s.id for s in everything])
        self._songs.delete_for_event(command.event_id)
