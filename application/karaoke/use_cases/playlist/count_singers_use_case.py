"""How many singers share the event's time."""

from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.playlist.count_singers_query import CountSingersQuery
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.rules.playlist_rules import singer_count


class CountSingersUseCase:
    def __init__(self, participations: ParticipationRepository):
        self._participations = participations

    def execute(self, query: CountSingersQuery) -> int:
        rows = self._participations.list_for_event(query.event.id)
        accepted_going = sum(
            1 for p in rows if p.placement is Placement.ACCEPTED and p.intent is Intent.GOING
        )
        return singer_count(query.event, accepted_going=accepted_going, now=query.now)
