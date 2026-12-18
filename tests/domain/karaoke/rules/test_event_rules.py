import uuid
from datetime import datetime, timedelta

import pytest

from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.event_exceptions import InvalidEvent
from domain.karaoke.exceptions.participation_exceptions import InviteOverflow
from domain.karaoke.rules.event_rules import (
    MAX_EVENT_MINUTES,
    check_invites_fit,
    check_new_event_duration,
    is_closed,
    order_for_placement,
    priority_tier,
    seats_taken,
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
