"""A singer asks to sing a song together."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.playlist.playlist_checks import require_singer, song_in_event
from domain.karaoke.entities.duet_request_entity import DuetRequest, DuetStatus
from domain.karaoke.exceptions.duet_request_exceptions import (
    CannotDuetOwnSong,
    DuetAlreadyRequested,
)


@dataclass(frozen=True)
class RequestDuetCommand:
    event_id: uuid.UUID
    song_id: uuid.UUID
    requester_id: uuid.UUID
    now: datetime


class RequestDuetUseCase:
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
        self._songs = songs
        self._duets = duets

    def execute(self, command: RequestDuetCommand) -> DuetRequest:
        """The requester's own time is not checked."""
        require_singer(
            self._events,
            self._participations,
            self._bans,
            event_id=command.event_id,
            participant_id=command.requester_id,
            now=command.now,
        )
        song = song_in_event(self._songs, command.event_id, command.song_id)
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
