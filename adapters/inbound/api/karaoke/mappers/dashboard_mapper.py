from adapters.inbound.api.karaoke.responses.dashboard_responses import (
    DashboardResponse,
    SignupCountsResponse,
)
from application.karaoke.results.users.dashboard_result import Dashboard
from domain.karaoke.rules.dashboard_rules import SignupStatus


def to_dashboard_response(dashboard: Dashboard) -> DashboardResponse:
    return DashboardResponse(
        users=dashboard.users,
        globally_banned_users=dashboard.globally_banned_users,
        open_events=dashboard.open_events,
        closed_events=dashboard.closed_events,
        signups=SignupCountsResponse(
            going=dashboard.signups[SignupStatus.GOING],
            waiting=dashboard.signups[SignupStatus.WAITING],
            not_going=dashboard.signups[SignupStatus.NOT_GOING],
            refused=dashboard.signups[SignupStatus.REFUSED],
        ),
        event_bans=dashboard.event_bans,
    )
