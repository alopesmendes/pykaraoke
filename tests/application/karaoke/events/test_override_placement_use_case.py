from application.karaoke.commands.events.override_placement_command import OverridePlacementCommand
from application.karaoke.use_cases.events.override_placement_use_case import (
    OverridePlacementUseCase,
)
from domain.karaoke.entities.participation_entity import Placement
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, BEFORE_DEADLINE


def test_admin_override_can_accept_beyond_capacity(events, participations, bans, songs, duets):
    event = add_big_event(events, capacity=1)
    join_event(events, participations, bans, event, invites=3, now=AFTER_DEADLINE)
    late, _ = join_event(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)

    OverridePlacementUseCase(events, participations, songs, duets).execute(
        OverridePlacementCommand(
            event_id=event.id,
            participant_id=late,
            placement=Placement.ACCEPTED,
            now=BEFORE_DEADLINE,
        )
    )

    assert participations.get(event.id, late).placement is Placement.ACCEPTED


def test_admin_can_refuse_a_participant(events, participations, bans, songs, duets):
    event = add_big_event(events)
    who, _ = join_event(events, participations, bans, event, now=AFTER_DEADLINE)

    refused = OverridePlacementUseCase(events, participations, songs, duets).execute(
        OverridePlacementCommand(
            event_id=event.id, participant_id=who, placement=Placement.REFUSED, now=BEFORE_DEADLINE
        )
    )

    assert refused.placement is Placement.REFUSED
