"""Wiring of the admin dashboard."""

from application.karaoke.queries.users.get_dashboard_query import GetDashboardQuery
from application.karaoke.results.users.dashboard_result import Dashboard
from application.karaoke.use_cases.users.get_dashboard_use_case import GetDashboardUseCase
from pykaraoke.composition.adapter_factories import (
    ban_repository,
    event_repository,
    participant_repository,
    participation_repository,
)


def get_dashboard(query: GetDashboardQuery) -> Dashboard:
    return GetDashboardUseCase(
        event_repository(), participant_repository(), participation_repository(), ban_repository()
    ).execute(query)
