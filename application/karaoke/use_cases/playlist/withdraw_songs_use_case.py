"""Remove a person's songs, and the duet requests they made, in open events."""

from application.karaoke.commands.playlist.withdraw_songs_command import WithdrawSongsCommand
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from domain.karaoke.rules.event_rules import is_closed


class WithdrawSongsUseCase:
    def __init__(
        self, events: EventRepository, songs: SongRepository, duets: DuetRequestRepository
    ):
        self._events = events
        self._songs = songs
        self._duets = duets

    def execute(self, command: WithdrawSongsCommand) -> None:
        """Closed events keep their history. With no event_id, every open event is cleared."""
        open_events = [
            e
            for e in self._events.list_all()
            if not is_closed(e, command.now)
            and (command.event_id is None or e.id == command.event_id)
        ]
        open_song_ids = {s.id for e in open_events for s in self._songs.list_for_event(e.id)}
        own = [
            s
            for s in self._songs.list_for_participant(command.participant_id)
            if s.id in open_song_ids
        ]
        self._duets.delete_for_songs([s.id for s in own])
        self._duets.delete_by_requester(command.participant_id, open_song_ids)
        for song in own:
            self._songs.delete(song.id)
