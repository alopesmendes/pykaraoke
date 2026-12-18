import uuid
from datetime import timedelta

from application.karaoke.commands.events.place_due_events_command import PlaceDueEventsCommand
from application.karaoke.commands.events.update_participation_command import (
    UpdateParticipationCommand,
)
from application.karaoke.use_cases.events.place_due_events_use_case import PlaceDueEventsUseCase
from application.karaoke.use_cases.events.update_participation_use_case import (
    UpdateParticipationUseCase,
)
from domain.karaoke.entities.participation_entity import Intent, Placement
from tests.fakes.builders.event_builders import add_big_event, join_event, seed_previous
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, BEFORE_DEADLINE, START


def test_tier_a_is_placed_before_tier_b_even_if_they_signed_up_later(events, participations, bans):
    event = add_big_event(events, capacity=2)
    tier_b = seed_previous(participations, events, placement=Placement.ACCEPTED)
    tier_a = uuid.uuid4()
    join_event(events, participations, bans, event, invites=0, now=BEFORE_DEADLINE, who=tier_b)
    join_event(
        events,
        participations,
        bans,
        event,
        invites=1,
        now=BEFORE_DEADLINE + timedelta(hours=1),
        who=tier_a,
    )

    PlaceDueEventsUseCase(events, participations).execute(PlaceDueEventsCommand(now=AFTER_DEADLINE))

    assert participations.get(event.id, tier_a).placement is Placement.ACCEPTED
    assert participations.get(event.id, tier_b).placement is Placement.WAITING


def test_within_a_tier_the_first_sign_up_gets_the_place(events, participations, bans):
    event = add_big_event(events, capacity=1)
    first, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    second, _ = join_event(
        events, participations, bans, event, now=BEFORE_DEADLINE + timedelta(hours=1)
    )

    PlaceDueEventsUseCase(events, participations).execute(PlaceDueEventsCommand(now=AFTER_DEADLINE))

    assert participations.get(event.id, first).placement is Placement.ACCEPTED
    assert participations.get(event.id, second).placement is Placement.WAITING


def test_placement_never_goes_over_capacity(events, participations, bans):
    event = add_big_event(events, capacity=3)
    join_event(events, participations, bans, event, invites=2, now=BEFORE_DEADLINE)
    join_event(
        events, participations, bans, event, invites=0, now=BEFORE_DEADLINE + timedelta(hours=1)
    )

    PlaceDueEventsUseCase(events, participations).execute(PlaceDueEventsCommand(now=AFTER_DEADLINE))

    accepted = [
        p for p in participations.list_for_event(event.id) if p.placement is Placement.ACCEPTED
    ]
    assert sum(1 + p.invites for p in accepted) <= 3


def test_placement_leaves_out_people_who_are_not_going(events, participations, bans, songs, duets):
    event = add_big_event(events, capacity=5)
    who, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
        UpdateParticipationCommand(
            event_id=event.id, participant_id=who, intent=Intent.NOT_GOING, now=BEFORE_DEADLINE
        )
    )

    PlaceDueEventsUseCase(events, participations).execute(PlaceDueEventsCommand(now=AFTER_DEADLINE))

    assert participations.get(event.id, who).placement is Placement.WAITING


def test_place_due_events_only_places_events_whose_deadline_has_passed(
    events, participations, bans
):
    due = add_big_event(events, capacity=5)
    not_due = add_big_event(events, capacity=5, starts_at=START + timedelta(days=30))
    due_who, _ = join_event(events, participations, bans, due, now=BEFORE_DEADLINE)
    not_due_who, _ = join_event(events, participations, bans, not_due, now=BEFORE_DEADLINE)

    PlaceDueEventsUseCase(events, participations).execute(PlaceDueEventsCommand(now=AFTER_DEADLINE))

    assert participations.get(due.id, due_who).placement is Placement.ACCEPTED
    assert participations.get(not_due.id, not_due_who).placement is Placement.WAITING
