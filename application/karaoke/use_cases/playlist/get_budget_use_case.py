"""A going participant reads their time budget."""

from dataclasses import dataclass

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.queries.playlist.count_singers_query import CountSingersQuery
from application.karaoke.queries.playlist.get_budget_query import GetBudgetQuery
from application.karaoke.queries.playlist.require_reader_query import RequireReaderQuery
from application.karaoke.use_cases.playlist.count_singers_use_case import CountSingersUseCase
from application.karaoke.use_cases.playlist.require_reader_use_case import RequireReaderUseCase
from domain.karaoke.rules.playlist_rules import approx_songs, time_share_seconds, used_seconds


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
        self._songs = songs
        self._require_reader = RequireReaderUseCase(events, participations)
        self._count_singers = CountSingersUseCase(participations)

    def execute(self, query: GetBudgetQuery) -> Budget:
        event = self._require_reader.execute(
            RequireReaderQuery(
                event_id=query.event_id, participant_id=query.participant_id, now=query.now
            )
        )
        everything = self._songs.list_for_event(query.event_id)
        singers = self._count_singers.execute(CountSingersQuery(event=event, now=query.now))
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
