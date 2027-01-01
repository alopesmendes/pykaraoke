"""Admin reads the counts of the site, one figure per question."""

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.users.get_dashboard_query import GetDashboardQuery
from application.karaoke.results.users.dashboard_result import Dashboard
from domain.karaoke.rules.dashboard_rules import SignupStatus, signup_status
from domain.karaoke.rules.event_rules import is_closed
from domain.karaoke.rules.user_rules import UserStatusFilter


class GetDashboardUseCase:
    def __init__(
        self,
        events: EventRepository,
        participants: ParticipantRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
    ):
        self._events = events
        self._participants = participants
        self._participations = participations
        self._bans = bans

    def execute(self, query: GetDashboardQuery) -> Dashboard:
        """Five queries, one per source, whatever the amount of data."""
        events = self._events.list_all()
        closed = sum(1 for event in events if is_closed(event, query.now))
        signups = dict.fromkeys(SignupStatus, 0)
        for participation in self._participations.list_all():
            signups[signup_status(participation)] += 1
        return Dashboard(
            users=self._participants.count(status=None, event_id=None, search="", role=None),
            globally_banned_users=self._participants.count(
                status=UserStatusFilter.GLOBALLY_BANNED, event_id=None, search="", role=None
            ),
            open_events=len(events) - closed,
            closed_events=closed,
            signups=signups,
            event_bans=sum(1 for ban in self._bans.list_all() if ban.event_id is not None),
        )
