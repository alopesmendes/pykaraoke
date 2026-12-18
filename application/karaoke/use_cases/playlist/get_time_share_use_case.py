"""The seconds each singer may fill."""

from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.playlist.count_singers_query import CountSingersQuery
from application.karaoke.queries.playlist.get_time_share_query import GetTimeShareQuery
from application.karaoke.use_cases.playlist.count_singers_use_case import CountSingersUseCase
from domain.karaoke.rules.playlist_rules import time_share_seconds


class GetTimeShareUseCase:
    def __init__(self, participations: ParticipationRepository):
        self._count_singers = CountSingersUseCase(participations)

    def execute(self, query: GetTimeShareQuery) -> int:
        singers = self._count_singers.execute(CountSingersQuery(event=query.event, now=query.now))
        return time_share_seconds(query.event, singers)
