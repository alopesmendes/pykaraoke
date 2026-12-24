import uuid
from datetime import timedelta

import pytest

from application.karaoke.queries.users.get_user_detail_query import GetUserDetailQuery
from application.karaoke.use_cases.users.get_user_detail_use_case import GetUserDetailUseCase
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.participant_exceptions import UserNotFound
from tests.fakes.builders.playlist_builders import START, add_event, seat
from tests.fakes.builders.user_builders import add_user, ban


@pytest.fixture
def detail(events, participants, participations, bans):
    use_case = GetUserDetailUseCase(events, participants, participations, bans)
    return lambda who: use_case.execute(GetUserDetailQuery(participant_id=who))


def test_detail_gives_the_profile_and_the_staff_and_ban_flags(detail, participants, bans):
    who = add_user(participants, "marie", fullname="Marie Curie", age_days=4)
    participants.grant_staff("marie")
    ban(bans, who)

    user = detail(who)

    assert (user.id, user.pseudo, user.fullname) == (who, "marie", "Marie Curie")
    assert user.created_at == START - timedelta(days=4)
    assert user.is_staff is True
    assert user.is_globally_banned is True


def test_detail_lists_each_event_with_intent_placement_and_invites_latest_first(
    detail, events, participants, participations
):
    who = add_user(participants, "marie")
    earlier = add_event(events, starts_at=START - timedelta(days=7))
    later = add_event(events)
    seat(participations, earlier, who, intent=Intent.NOT_GOING, placement=Placement.REFUSED)
    seat(participations, later, who, placement=Placement.WAITING)

    user = detail(who)

    assert [(e.event_id, e.intent, e.placement) for e in user.events] == [
        (later.id, Intent.GOING, Placement.WAITING),
        (earlier.id, Intent.NOT_GOING, Placement.REFUSED),
    ]
    assert user.is_staff is False
    assert user.is_globally_banned is False


def test_an_event_ban_shows_on_its_event_even_without_a_sign_up(
    detail, events, participants, participations, bans
):
    who = add_user(participants, "marie")
    signed, banned_only = add_event(events), add_event(events, starts_at=START + timedelta(days=7))
    seat(participations, signed, who)
    ban(bans, who, banned_only)

    entries = {e.event_id: e for e in detail(who).events}

    assert entries[signed.id].is_banned is False
    assert entries[banned_only.id].is_banned is True
    assert (entries[banned_only.id].intent, entries[banned_only.id].placement) == (None, None)
    assert entries[banned_only.id].invites == 0


def test_a_global_ban_is_not_an_event_ban(detail, events, participants, participations, bans):
    who = add_user(participants, "marie")
    event = add_event(events)
    seat(participations, event, who)
    ban(bans, who)

    user = detail(who)

    assert user.is_globally_banned is True
    assert [e.is_banned for e in user.events] == [False]


def test_other_users_events_are_left_out(detail, events, participants, participations):
    who, other = add_user(participants, "marie"), add_user(participants, "bob")
    seat(participations, add_event(events), other)

    assert detail(who).events == []


def test_detail_of_an_unknown_user_is_refused(detail):
    with pytest.raises(UserNotFound):
        detail(uuid.uuid4())


def test_detail_says_whether_the_account_is_verified(detail, participants):
    who = add_user(participants, "marie")
    assert detail(who).is_verified is False

    participants.mark_verified(who, START)

    assert detail(who).is_verified is True
