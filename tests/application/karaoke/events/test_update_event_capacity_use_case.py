from datetime import timedelta

import pytest

from application.karaoke.commands.events.place_due_events_command import PlaceDueEventsCommand
from application.karaoke.commands.events.update_event_capacity_command import (
    UpdateEventCapacityCommand,
)
from application.karaoke.use_cases.events.place_due_events_use_case import PlaceDueEventsUseCase
from application.karaoke.use_cases.events.update_event_capacity_use_case import (
    UpdateEventCapacityUseCase,
)
from domain.karaoke.entities.participation_entity import Placement
from domain.karaoke.exceptions.event_exceptions import (
    CapacityBelowSeatsTaken,
    EventStarted,
    InvalidEvent,
)
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import (
    AFTER_DEADLINE,
    AFTER_START,
    BEFORE_DEADLINE,
)


def change_capacity(events, participations, event, capacity, now=AFTER_DEADLINE):
    return UpdateEventCapacityUseCase(events, participations).execute(
        UpdateEventCapacityCommand(event_id=event.id, capacity=capacity, now=now)
    )


def test_update_event_capacity_saves_the_new_value(events, participations):
    event = add_big_event(events, capacity=5)

    updated = change_capacity(events, participations, event, 8)

    assert updated.capacity == 8
    assert events.get(event.id).capacity == 8


def test_update_event_capacity_is_refused_when_out_of_range(events, participations):
    event = add_big_event(events, capacity=5)

    for capacity in (0, 21):
        with pytest.raises(InvalidEvent):
            change_capacity(events, participations, event, capacity)

    assert events.get(event.id).capacity == 5


def test_update_event_capacity_keeps_placements_when_lowered(events, participations, bans):
    event = add_big_event(events, capacity=5)
    first, _ = join_event(events, participations, bans, event, now=AFTER_DEADLINE)
    second, _ = join_event(events, participations, bans, event, now=AFTER_DEADLINE)
    before = {who: participations.get(event.id, who).placement for who in (first, second)}

    change_capacity(events, participations, event, 2)

    assert {who: participations.get(event.id, who).placement for who in (first, second)} == before
    assert all(placement is Placement.ACCEPTED for placement in before.values())


def test_update_event_capacity_promotes_waiting_guests_by_date_when_raised(
    events, participations, bans
):
    event = add_big_event(events, capacity=1)
    first, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    second, _ = join_event(
        events, participations, bans, event, now=BEFORE_DEADLINE + timedelta(hours=1)
    )
    PlaceDueEventsUseCase(events, participations).execute(PlaceDueEventsCommand(now=AFTER_DEADLINE))
    assert participations.get(event.id, first).placement is Placement.ACCEPTED
    assert participations.get(event.id, second).placement is Placement.WAITING

    change_capacity(events, participations, event, 2)

    assert participations.get(event.id, second).placement is Placement.ACCEPTED


def test_update_event_capacity_waits_for_the_deadline_to_promote(events, participations, bans):
    event = add_big_event(events, capacity=1)
    join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    waiting, _ = join_event(
        events, participations, bans, event, now=BEFORE_DEADLINE + timedelta(hours=1)
    )

    change_capacity(events, participations, event, 2, now=BEFORE_DEADLINE)

    assert participations.get(event.id, waiting).placement is Placement.WAITING


def test_update_event_capacity_is_refused_when_below_seats_taken(events, participations, bans):
    event = add_big_event(events, capacity=5)
    who, _ = join_event(events, participations, bans, event, invites=2, now=AFTER_DEADLINE)

    with pytest.raises(CapacityBelowSeatsTaken):
        change_capacity(events, participations, event, 2)

    assert events.get(event.id).capacity == 5
    assert participations.get(event.id, who).placement is Placement.ACCEPTED


def test_update_event_capacity_is_refused_when_the_event_has_started(events, participations, bans):
    event = add_big_event(events, capacity=1)
    first, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    second, _ = join_event(
        events, participations, bans, event, now=BEFORE_DEADLINE + timedelta(hours=1)
    )
    PlaceDueEventsUseCase(events, participations).execute(PlaceDueEventsCommand(now=AFTER_DEADLINE))

    with pytest.raises(EventStarted):
        change_capacity(events, participations, event, 2, now=AFTER_START)

    assert events.get(event.id).capacity == 1
    assert participations.get(event.id, second).placement is Placement.WAITING
    assert participations.get(event.id, first).placement is Placement.ACCEPTED
