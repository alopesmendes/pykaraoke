"""A singer removes one of their songs."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.events.event_checks import require_open_event
from application.karaoke.use_cases.playlist.playlist_checks import own_song


@dataclass(frozen=True)
class DeleteSongCommand:
    event_id: uuid.UUID
    song_id: uuid.UUID
    owner_id: uuid.UUID
    now: datetime


class DeleteSongUseCase:
    def __init__(
        self, events: EventRepository, songs: SongRepository, duets: DuetRequestRepository
    ):
        self._events = events
        self._songs = songs
        self._duets = duets

    def execute(self, command: DeleteSongCommand) -> None:
        require_open_event(self._events, command.event_id, command.now)
        song = own_song(self._songs, command.event_id, command.song_id, command.owner_id)
        self._duets.delete_for_songs([song.id])
        self._songs.delete(song.id)
