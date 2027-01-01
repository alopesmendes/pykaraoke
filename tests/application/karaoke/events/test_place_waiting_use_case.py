import uuid
from datetime import timedelta

from application.karaoke.commands.events.place_waiting_command import PlaceWaitingCommand
from application.karaoke.use_cases.events.place_waiting_use_case import PlaceWaitingUseCase
from domain.karaoke.entities.participation_entity import Placement
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE
from tests.fakes.repositories.fake_event_repository import FakeEventRepository
from tests.fakes.repositories.fake_participation_repository import FakeParticipationRepository


class ReadsRecordingEvents(FakeEventRepository):
    """Records each read of an event, and whether the event was locked at that moment."""

    def __init__(self):
        super().__init__()
        self.reads: list[uuid.UUID] = []
        self.reads_before_lock: list[uuid.UUID] = []

    def get(self, event_id: uuid.UUID):
        self.reads.append(event_id)
        if event_id not in self.locked:
            self.reads_before_lock.append(event_id)
        return super().get(event_id)


def test_place_waiting_locks_the_event_before_reading_it(bans):
    events = ReadsRecordingEvents()
    participations = FakeParticipationRepository(events)
    event = add_big_event(events, capacity=2)
    join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    events.locked.clear()
    events.reads.clear()

    PlaceWaitingUseCase(events, participations).execute(PlaceWaitingCommand(event=event))

    assert events.reads == [event.id]
    assert events.reads_before_lock == []


def test_place_waiting_rechecks_capacity_when_lowered_before_the_lock(events, participations, bans):
    event = add_big_event(events, capacity=3)
    first, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    second, _ = join_event(
        events, participations, bans, event, now=BEFORE_DEADLINE + timedelta(hours=1)
    )
    third, _ = join_event(
        events, participations, bans, event, now=BEFORE_DEADLINE + timedelta(hours=2)
    )
    stale_event = events.get(event.id)

    # An admin lowers the capacity after the caller read the event, before placement locks it.
    events.update_capacity(event.id, 1)

    PlaceWaitingUseCase(events, participations).execute(PlaceWaitingCommand(event=stale_event))

    assert participations.get(event.id, first).placement is Placement.ACCEPTED
    assert participations.get(event.id, second).placement is Placement.WAITING
    assert participations.get(event.id, third).placement is Placement.WAITING
