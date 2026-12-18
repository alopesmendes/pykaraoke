"""Admin deletes an event that has not started."""

from application.karaoke.commands.events.delete_event_command import DeleteEventCommand
from application.karaoke.commands.playlist.remove_playlist_command import RemovePlaylistCommand
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.queries.events.get_event_query import GetEventQuery
from application.karaoke.use_cases.events.get_event_use_case import GetEventUseCase
from application.karaoke.use_cases.playlist.remove_playlist_use_case import RemovePlaylistUseCase
from domain.karaoke.exceptions.event_exceptions import EventStarted
from domain.karaoke.rules.event_rules import is_closed


class DeleteEventUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
        songs: SongRepository,
        duets: DuetRequestRepository,
    ):
        self._events = events
        self._participations = participations
        self._bans = bans
        self._remove_playlist = RemovePlaylistUseCase(songs, duets)
        self._get_event = GetEventUseCase(events)

    def execute(self, command: DeleteEventCommand) -> None:
        """Hard delete. The playlist, participations and bans go with the event."""
        event = self._get_event.execute(GetEventQuery(event_id=command.event_id))
        if is_closed(event, command.now):
            raise EventStarted(str(command.event_id))
        self._remove_playlist.execute(RemovePlaylistCommand(event_id=command.event_id))
        self._participations.delete_for_event(command.event_id)
        self._bans.delete_for_event(command.event_id)
        self._events.delete(command.event_id)
