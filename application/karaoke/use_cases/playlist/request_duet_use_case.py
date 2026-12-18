"""A singer asks to sing a song together."""

import uuid

from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.queries.playlist.get_event_song_query import GetEventSongQuery
from application.karaoke.queries.playlist.require_singer_query import RequireSingerQuery
from application.karaoke.use_cases.playlist.get_event_song_use_case import GetEventSongUseCase
from application.karaoke.use_cases.playlist.require_singer_use_case import RequireSingerUseCase
from domain.karaoke.entities.duet_request_entity import DuetRequest, DuetStatus
from domain.karaoke.exceptions.duet_request_exceptions import (
    CannotDuetOwnSong,
    DuetAlreadyRequested,
)


class RequestDuetUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
        songs: SongRepository,
        duets: DuetRequestRepository,
    ):
        self._duets = duets
        self._require_singer = RequireSingerUseCase(events, participations, bans)
        self._get_event_song = GetEventSongUseCase(songs)

    def execute(self, command: RequestDuetCommand) -> DuetRequest:
        """The requester's own time is not checked."""
        self._require_singer.execute(
            RequireSingerQuery(
                event_id=command.event_id, participant_id=command.requester_id, now=command.now
            )
        )
        song = self._get_event_song.execute(
            GetEventSongQuery(event_id=command.event_id, song_id=command.song_id)
        )
        if song.owner_id == command.requester_id:
            raise CannotDuetOwnSong(str(command.song_id))
        asked = self._duets.list_for_songs([song.id])
        if any(d.requester_id == command.requester_id for d in asked):
            raise DuetAlreadyRequested(str(command.song_id))
        request = DuetRequest(
            id=uuid.uuid4(),
            song_id=song.id,
            requester_id=command.requester_id,
            status=DuetStatus.PENDING,
            created_at=command.now,
        )
        self._duets.add(request)
        return request
