import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.event_exceptions import InvalidEvent
from domain.karaoke.exceptions.participation_exceptions import InvalidInvites, InviteOverflow
from domain.karaoke.rules.event_rules import (
    MAX_CAPACITY,
    MAX_EVENT_MINUTES,
    MAX_INVITES,
    check_invites_fit,
    check_new_event_capacity,
    check_new_event_duration,
    check_new_invites,
    has_ended,
    is_closed,
    is_on_day,
    next_event_start,
    order_for_placement,
    priority_tier,
    seats_taken,
    starts_at_on,
)

START = datetime(2027, 1, 10, 20, 0)


def make_event(capacity: int = 5) -> Event:
    return Event(
        id=uuid.uuid4(),
        title="Karaoke du 10 janvier",
        place="Chez Marie",
        starts_at=START,
        capacity=capacity,
        signup_deadline=START - timedelta(days=1),
    )


def make_participation(
    *,
    placement: Placement = Placement.WAITING,
    intent: Intent = Intent.GOING,
    invites: int = 0,
    signed_up_at: datetime = START,
    event_id: uuid.UUID | None = None,
) -> Participation:
    return Participation(
        id=uuid.uuid4(),
        event_id=event_id or uuid.uuid4(),
        participant_id=uuid.uuid4(),
        intent=intent,
        placement=placement,
        invites=invites,
        signed_up_at=signed_up_at,
    )


# is_closed: an event is over once its start time has passed


def test_event_is_open_before_it_starts():
    assert is_closed(make_event(), START - timedelta(seconds=1)) is False


def test_event_is_closed_at_its_start_time():
    assert is_closed(make_event(), START) is True


def test_event_is_closed_after_it_started():
    assert is_closed(make_event(), START + timedelta(hours=3)) is True


# seats: a participant going and accepted takes 1 + invites seats; invites have no account


def test_accepted_and_going_takes_participant_plus_invites():
    p = make_participation(placement=Placement.ACCEPTED, invites=2)
    assert seats_taken([p]) == 3


def test_waiting_participation_takes_no_seat():
    p = make_participation(placement=Placement.WAITING, invites=2)
    assert seats_taken([p]) == 0


def test_not_going_participation_takes_no_seat():
    p = make_participation(placement=Placement.ACCEPTED, intent=Intent.NOT_GOING, invites=2)
    assert seats_taken([p]) == 0


def test_seats_taken_sums_all_accepted_going_participations():
    people = [
        make_participation(placement=Placement.ACCEPTED, invites=1),
        make_participation(placement=Placement.ACCEPTED, invites=0),
        make_participation(placement=Placement.REFUSED, invites=3),
    ]
    assert seats_taken(people) == 3


# invite change: an overflowing change is refused and nothing is saved


def test_invite_change_that_fits_is_accepted():
    event = make_event(capacity=5)
    check_invites_fit(event, others_seats=2, new_invites=2)


def test_invite_change_over_capacity_is_refused():
    event = make_event(capacity=5)
    with pytest.raises(InviteOverflow):
        check_invites_fit(event, others_seats=2, new_invites=3)


# priority: a participant who had a place last time goes after one who did not


def test_first_time_participant_is_tier_a():
    assert priority_tier(previous=None) == 0


def test_previously_waiting_participant_is_tier_a():
    previous = make_participation(placement=Placement.WAITING)
    assert priority_tier(previous) == 0


def test_previously_refused_participant_is_tier_a():
    previous = make_participation(placement=Placement.REFUSED)
    assert priority_tier(previous) == 0


def test_previously_accepted_participant_is_tier_b():
    previous = make_participation(placement=Placement.ACCEPTED)
    assert priority_tier(previous) == 1


def test_tier_a_is_ordered_before_tier_b_then_first_come():
    base = START - timedelta(days=5)
    accepted_early = (make_participation(signed_up_at=base), 1)
    waiting_late = (make_participation(signed_up_at=base + timedelta(hours=2)), 0)
    waiting_early = (make_participation(signed_up_at=base + timedelta(hours=1)), 0)

    ordered = order_for_placement([accepted_early, waiting_late, waiting_early])

    assert ordered == [waiting_early[0], waiting_late[0], accepted_early[0]]


def test_a_new_event_may_last_exactly_the_maximum():
    check_new_event_duration(MAX_EVENT_MINUTES)


def test_a_new_event_longer_than_the_maximum_is_refused():
    with pytest.raises(InvalidEvent):
        check_new_event_duration(MAX_EVENT_MINUTES + 1)


def test_a_participant_may_bring_exactly_the_maximum_invites():
    check_new_invites(MAX_INVITES)


def test_more_than_three_invites_are_refused():
    assert MAX_INVITES == 3
    with pytest.raises(InvalidInvites):
        check_new_invites(MAX_INVITES + 1)


def test_a_new_event_may_have_exactly_twenty_seats():
    assert MAX_CAPACITY == 20
    check_new_event_capacity(20)


def test_a_new_event_with_more_than_twenty_seats_is_refused():
    with pytest.raises(InvalidEvent):
        check_new_event_capacity(21)


def test_next_event_start_from_a_weekday_is_the_coming_saturday():
    # Wednesday 2027-01-06, noon in Paris
    start = next_event_start(datetime(2027, 1, 6, 11, 0, tzinfo=UTC))

    assert (start.year, start.month, start.day, start.hour, start.minute) == (2027, 1, 9, 18, 0)
    assert start.utcoffset() == timedelta(hours=1)


def test_next_event_start_on_a_saturday_before_18h_is_that_day():
    start = next_event_start(datetime(2027, 1, 9, 16, 59, tzinfo=UTC))  # 17h59 Paris

    assert (start.day, start.hour) == (9, 18)


def test_next_event_start_on_a_saturday_at_18h_is_the_following_one():
    start = next_event_start(datetime(2027, 1, 9, 17, 0, tzinfo=UTC))  # 18h00 Paris

    assert (start.month, start.day, start.hour) == (1, 16, 18)


def test_next_event_start_on_a_saturday_after_18h_is_the_following_one():
    start = next_event_start(datetime(2027, 1, 9, 21, 0, tzinfo=UTC))

    assert (start.month, start.day, start.hour) == (1, 16, 18)


def test_next_event_start_uses_the_paris_day_not_the_utc_day():
    # Friday 23h30 UTC is already Saturday 00h30 in Paris (winter): the same Saturday at 18h.
    start = next_event_start(datetime(2027, 1, 8, 23, 30, tzinfo=UTC))

    assert (start.day, start.hour) == (9, 18)


def test_next_event_start_stays_at_18h_across_the_summer_clock_change():
    # Saturday 2027-03-27, the day before the change: 18h Paris is UTC+1; a week on it is UTC+2.
    start = next_event_start(datetime(2027, 3, 27, 18, 0, tzinfo=UTC))

    assert (start.month, start.day, start.hour) == (4, 3, 18)
    assert start.utcoffset() == timedelta(hours=2)


def test_event_has_ended_only_after_its_whole_duration():
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=datetime(2027, 1, 10, 20, 0, tzinfo=UTC),
        capacity=3,
        signup_deadline=datetime(2027, 1, 9, 20, 0, tzinfo=UTC),
        duration_minutes=180,
    )
    ends_at = datetime(2027, 1, 10, 23, 0, tzinfo=UTC)

    assert not has_ended(event, ends_at - timedelta(seconds=1))
    assert has_ended(event, ends_at)
    assert is_on_day(event, date(2027, 1, 10))
    assert starts_at_on(date(2027, 1, 16)).hour == 18
    assert starts_at_on(date(2027, 1, 16)).utcoffset() == timedelta(hours=1)
