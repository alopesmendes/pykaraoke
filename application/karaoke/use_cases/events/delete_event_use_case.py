"""Admin deletes an event that has not started."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.events.event_checks import require_event
from application.karaoke.use_cases.playlist.song_withdrawal import remove_playlist
from domain.karaoke.exceptions.event_exceptions import EventStarted
from domain.karaoke.rules.event_rules import is_closed


@dataclass(frozen=True)
class DeleteEventCommand:
    event_id: uuid.UUID
    now: datetime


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
        self._songs = songs
        self._duets = duets

    def execute(self, command: DeleteEventCommand) -> None:
        """Hard delete. The playlist, participations and bans go with the event."""
        event = require_event(self._events, command.event_id)
        if is_closed(event, command.now):
            raise EventStarted(str(command.event_id))
        remove_playlist(self._songs, self._duets, event_id=command.event_id)
        self._participations.delete_for_event(command.event_id)
        self._bans.delete_for_event(command.event_id)
        self._events.delete(command.event_id)
