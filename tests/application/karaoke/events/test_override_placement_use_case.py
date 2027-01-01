from application.karaoke.commands.events.override_placement_command import OverridePlacementCommand
from application.karaoke.use_cases.events.override_placement_use_case import (
    OverridePlacementUseCase,
)
from domain.karaoke.entities.participation_entity import Placement
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, BEFORE_DEADLINE
from tests.fakes.repositories.fake_event_repository import FakeEventRepository
from tests.fakes.repositories.fake_participation_repository import FakeParticipationRepository


class WritesRecordingParticipations(FakeParticipationRepository):
    """Records each write to a participation whose event was not locked at that moment."""

    def __init__(self, events: FakeEventRepository):
        super().__init__(events)
        self.unlocked_writes = []

    def update(self, participation):
        if participation.event_id not in self.events.locked:
            self.unlocked_writes.append(participation.event_id)
        super().update(participation)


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


def test_override_placement_locks_the_event_before_writing(events, bans, songs, duets):
    participations = WritesRecordingParticipations(events)
    event = add_big_event(events)
    who, _ = join_event(events, participations, bans, event, now=AFTER_DEADLINE)
    events.locked.clear()

    OverridePlacementUseCase(events, participations, songs, duets).execute(
        OverridePlacementCommand(
            event_id=event.id, participant_id=who, placement=Placement.REFUSED, now=BEFORE_DEADLINE
        )
    )

    assert event.id in events.locked
    assert participations.unlocked_writes == []
