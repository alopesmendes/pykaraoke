"""A going participant reads their time budget."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.playlist.playlist_checks import require_reader, singers_of
from domain.karaoke.rules.playlist_rules import approx_songs, time_share_seconds, used_seconds


@dataclass(frozen=True)
class GetBudgetQuery:
    event_id: uuid.UUID
    participant_id: uuid.UUID
    now: datetime


@dataclass(frozen=True)
class Budget:
    event_seconds: int
    singers: int
    share_seconds: int
    approx_songs: int
    used_seconds: int
    remaining_share_seconds: int
    event_remaining_seconds: int


class GetBudgetUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        songs: SongRepository,
    ):
        self._events = events
        self._participations = participations
        self._songs = songs

    def execute(self, query: GetBudgetQuery) -> Budget:
        event = require_reader(
            self._events,
            self._participations,
            event_id=query.event_id,
            participant_id=query.participant_id,
            now=query.now,
        )
        everything = self._songs.list_for_event(query.event_id)
        singers = singers_of(event, self._participations, query.now)
        share = time_share_seconds(event, singers)
        mine = used_seconds(everything, query.participant_id)
        event_seconds = event.duration_minutes * 60
        total = sum(s.duration_seconds for s in everything)
        return Budget(
            event_seconds=event_seconds,
            singers=singers,
            share_seconds=share,
            approx_songs=approx_songs(share),
            used_seconds=mine,
            remaining_share_seconds=max(share - mine, 0),
            event_remaining_seconds=max(event_seconds - total, 0),
        )
