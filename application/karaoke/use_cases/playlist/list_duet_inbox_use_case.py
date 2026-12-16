"""An owner reads the duet requests on their songs."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.events.event_checks import require_open_event
from domain.karaoke.entities.duet_request_entity import DuetRequest, DuetStatus
from domain.karaoke.exceptions.song_exceptions import NotSongOwner


@dataclass(frozen=True)
class ListDuetInboxQuery:
    event_id: uuid.UUID
    owner_id: uuid.UUID
    now: datetime


@dataclass(frozen=True)
class DuetInboxItem:
    request: DuetRequest
    song_title: str
    requester_pseudo: str


class ListDuetInboxUseCase:
    def __init__(
        self,
        events: EventRepository,
        songs: SongRepository,
        duets: DuetRequestRepository,
        participants: ParticipantRepository,
    ):
        self._events = events
        self._songs = songs
        self._duets = duets
        self._participants = participants

    def execute(self, query: ListDuetInboxQuery) -> list[DuetInboxItem]:
        """Pending requests only. A caller with no song here is refused."""
        require_open_event(self._events, query.event_id, query.now)
        mine = self._songs.list_for_owner(query.event_id, query.owner_id)
        if not mine:
            raise NotSongOwner(str(query.event_id))
        titles = {song.id: song.title for song in mine}
        pending = [d for d in self._duets.list_for_songs(titles) if d.status is DuetStatus.PENDING]
        people = self._participants.get_many(d.requester_id for d in pending)
        return [
            DuetInboxItem(
                request=d,
                song_title=titles[d.song_id],
                requester_pseudo=people[d.requester_id].pseudo,
            )
            for d in pending
            if d.requester_id in people
        ]
