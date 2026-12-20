from datetime import timedelta

import pytest

from application.karaoke.queries.users.get_dashboard_query import GetDashboardQuery
from application.karaoke.use_cases.users.get_dashboard_use_case import GetDashboardUseCase
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.rules.dashboard_rules import SignupStatus
from tests.fakes.builders.playlist_builders import (
    AFTER_START,
    BEFORE_DEADLINE,
    START,
    add_event,
    seat,
)
from tests.fakes.builders.user_builders import add_user, ban


@pytest.fixture
def dashboard(events, participants, participations, bans):
    use_case = GetDashboardUseCase(events, participants, participations, bans)
    return lambda now=BEFORE_DEADLINE: use_case.execute(GetDashboardQuery(now=now))


def test_an_empty_site_gives_zeros_everywhere(dashboard):
    result = dashboard()

    assert (result.users, result.globally_banned_users) == (0, 0)
    assert (result.open_events, result.closed_events, result.event_bans) == (0, 0, 0)
    assert result.signups == dict.fromkeys(SignupStatus, 0)


def test_users_and_globally_banned_users_are_counted(dashboard, participants, bans):
    add_user(participants, "marie")
    ban(bans, add_user(participants, "bob"))
    add_user(participants, "carol")

    result = dashboard()

    assert (result.users, result.globally_banned_users) == (3, 1)


def test_events_are_open_until_they_start_and_closed_after(dashboard, events):
    add_event(events, starts_at=START)
    add_event(events, starts_at=START + timedelta(days=7))
    add_event(events, starts_at=START - timedelta(days=7))

    before = dashboard(BEFORE_DEADLINE)
    after = dashboard(AFTER_START)

    assert (before.open_events, before.closed_events) == (2, 1)
    assert (after.open_events, after.closed_events) == (1, 2)


def test_each_signup_is_counted_in_exactly_one_status(
    dashboard, events, participants, participations
):
    event = add_event(events)
    plan = [
        (Intent.GOING, Placement.ACCEPTED),
        (Intent.GOING, Placement.ACCEPTED),
        (Intent.GOING, Placement.WAITING),
        (Intent.GOING, Placement.REFUSED),
        (Intent.NOT_GOING, Placement.REFUSED),
    ]
    for number, (intent, placement) in enumerate(plan):
        seat(
            participations,
            event,
            add_user(participants, f"user{number}"),
            intent=intent,
            placement=placement,
        )

    result = dashboard()

    assert result.signups == {
        SignupStatus.GOING: 2,
        SignupStatus.WAITING: 1,
        SignupStatus.NOT_GOING: 1,
        SignupStatus.REFUSED: 1,
    }
    assert sum(result.signups.values()) == len(plan)


def test_signups_are_counted_across_events(dashboard, events, participants, participations):
    who = add_user(participants, "marie")
    for _ in range(3):
        seat(participations, add_event(events), who)

    assert dashboard().signups[SignupStatus.GOING] == 3


def test_a_global_ban_is_not_an_event_ban(dashboard, events, participants, bans):
    event = add_event(events)
    marie, bob = add_user(participants, "marie"), add_user(participants, "bob")
    ban(bans, marie)
    ban(bans, bob, event)
    ban(bans, marie, event)

    result = dashboard()

    assert result.globally_banned_users == 1
    assert result.event_bans == 2
