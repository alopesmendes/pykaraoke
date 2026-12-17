"""An owner accepts or declines a duet request."""

from dataclasses import replace

from application.karaoke.commands.playlist.answer_duet_command import AnswerDuetCommand
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.events.event_checks import require_open_event
from domain.karaoke.entities.duet_request_entity import DuetRequest, DuetStatus
from domain.karaoke.exceptions.duet_request_exceptions import DuetRequestNotFound, InvalidDuetAnswer
from domain.karaoke.exceptions.song_exceptions import NotSongOwner


class AnswerDuetUseCase:
    def __init__(
        self, events: EventRepository, songs: SongRepository, duets: DuetRequestRepository
    ):
        self._events = events
        self._songs = songs
        self._duets = duets

    def execute(self, command: AnswerDuetCommand) -> DuetRequest:
        require_open_event(self._events, command.event_id, command.now)
        if command.status is DuetStatus.PENDING:
            raise InvalidDuetAnswer("a duet is accepted or declined")
        request = self._duets.get(command.request_id)
        if request is None:
            raise DuetRequestNotFound(str(command.request_id))
        song = self._songs.get(request.song_id)
        if song is None or song.event_id != command.event_id:
            raise DuetRequestNotFound(str(command.request_id))
        if song.owner_id != command.owner_id:
            raise NotSongOwner(str(song.id))
        updated = replace(request, status=command.status)
        self._duets.update(updated)
        return updated
