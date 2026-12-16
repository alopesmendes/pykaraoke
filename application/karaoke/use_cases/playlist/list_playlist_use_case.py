"""A going participant reads one page of the playlist."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.playlist.playlist_checks import require_reader
from domain.karaoke.entities.duet_request_entity import DuetStatus
from domain.karaoke.entities.song_entity import Song


@dataclass(frozen=True)
class ListPlaylistQuery:
    event_id: uuid.UUID
    participant_id: uuid.UUID
    now: datetime
    page: int = 1
    page_size: int = 20


@dataclass(frozen=True)
class PlaylistItem:
    song: Song
    owner_pseudo: str
    co_singers: list[str]
    is_mine: bool


@dataclass(frozen=True)
class PlaylistPage:
    count: int
    page: int
    page_size: int
    items: list[PlaylistItem]


class ListPlaylistUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        songs: SongRepository,
        duets: DuetRequestRepository,
        participants: ParticipantRepository,
    ):
        self._events = events
        self._participations = participations
        self._songs = songs
        self._duets = duets
        self._participants = participants

    def execute(self, query: ListPlaylistQuery) -> PlaylistPage:
        """A fixed number of queries, whatever the page size."""
        require_reader(
            self._events,
            self._participations,
            event_id=query.event_id,
            participant_id=query.participant_id,
            now=query.now,
        )
        count = self._songs.count(query.event_id)
        rows = self._songs.list_page(
            query.event_id, limit=query.page_size, offset=(query.page - 1) * query.page_size
        )
        accepted = [
            d
            for d in self._duets.list_for_songs(s.id for s in rows)
            if d.status is DuetStatus.ACCEPTED
        ]
        people = self._participants.get_many(
            [s.owner_id for s in rows] + [d.requester_id for d in accepted]
        )
        co_singers: dict[uuid.UUID, list[str]] = {}
        for duet in accepted:
            if duet.requester_id in people:
                co_singers.setdefault(duet.song_id, []).append(people[duet.requester_id].pseudo)
        items = [
            PlaylistItem(
                song=song,
                owner_pseudo=people[song.owner_id].pseudo if song.owner_id in people else "",
                co_singers=co_singers.get(song.id, []),
                is_mine=song.owner_id == query.participant_id,
            )
            for song in rows
        ]
        return PlaylistPage(count=count, page=query.page, page_size=query.page_size, items=items)
