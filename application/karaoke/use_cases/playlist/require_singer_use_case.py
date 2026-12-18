"""Only accepted, going participants add songs or ask for duets."""

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.queries.playlist.require_singer_query import RequireSingerQuery
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.ban_exceptions import BannedFromEvent
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound
from domain.karaoke.exceptions.song_exceptions import NotASinger


class RequireSingerUseCase:
    def __init__(
        self, events: EventRepository, participations: ParticipationRepository, bans: BanRepository
    ):
        self._participations = participations
        self._bans = bans
        self._get_open_event = GetOpenEventUseCase(events)

    def execute(self, query: RequireSingerQuery) -> Event:
        event = self._get_open_event.execute(
            GetOpenEventQuery(event_id=query.event_id, now=query.now)
        )
        if self._bans.is_banned_from(query.participant_id, query.event_id):
            raise BannedFromEvent(str(query.event_id))
        row = self._participations.get(query.event_id, query.participant_id)
        if row is None:
            raise ParticipationNotFound(str(query.event_id))
        if row.intent is not Intent.GOING or row.placement is not Placement.ACCEPTED:
            raise NotASinger(str(query.event_id))
        return event
