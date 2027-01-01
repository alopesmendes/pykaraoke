"""Placement races, run on Postgres: two real transactions, with the event lock doing the work.

SQLite locks the whole database on a write, so these tests skip there. The suite runs them when
DATABASE_URL points at Postgres.
"""

import threading
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from django.db import connection, transaction

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.repositories.event_repository_impl import EventRepositoryImpl
from adapters.outbound.db.karaoke.repositories.participation_repository_impl import (
    ParticipationRepositoryImpl,
)
from application.karaoke.commands.events.override_placement_command import OverridePlacementCommand
from application.karaoke.commands.events.update_event_capacity_command import (
    UpdateEventCapacityCommand,
)
from application.karaoke.use_cases.events.update_event_capacity_use_case import (
    UpdateEventCapacityUseCase,
)
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from pykaraoke.composition.events_composition import override_placement

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(connection.vendor != "postgresql", reason="needs Postgres row locks"),
]

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)
BEFORE_DEADLINE = START - timedelta(days=5)
AFTER_DEADLINE = START - timedelta(hours=1)


def make_event() -> Event:
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=START,
        capacity=5,
        signup_deadline=START - timedelta(days=1),
    )
    EventRepositoryImpl().add(event)
    return event


def make_waiting_person(event: Event) -> uuid.UUID:
    person_id = uuid.uuid4()
    ParticipantModel.objects.create(
        id=person_id, fullname="Marie Curie", pseudo=f"p{person_id.hex[:8]}", created_at=START
    )
    ParticipationRepositoryImpl().add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=person_id,
            signed_up_at=BEFORE_DEADLINE,
            intent=Intent.GOING,
            placement=Placement.WAITING,
            invites=0,
        )
    )
    return person_id


class AdminRefusesWhenRaiseWrites(ParticipationRepositoryImpl):
    """Starts the admin's refusal in another thread just before the raise writes an acceptance.

    The refusal gets one second to finish. With the raise holding the event lock, it has to wait
    for the raise to commit. Without that lock it finishes first, and the raise's stale write wins.
    """

    def __init__(self, event_id: uuid.UUID, participant_id: uuid.UUID):
        self.event_id = event_id
        self.participant_id = participant_id
        self.worker: threading.Thread | None = None
        self.errors: list[BaseException] = []

    def update(self, participation: Participation) -> None:
        if participation.placement is Placement.ACCEPTED and self.worker is None:
            self.worker = threading.Thread(target=self._refuse_in_own_connection)
            self.worker.start()
            self.worker.join(timeout=1.0)
        super().update(participation)

    def _refuse_in_own_connection(self) -> None:
        try:
            override_placement(
                OverridePlacementCommand(
                    event_id=self.event_id,
                    participant_id=self.participant_id,
                    placement=Placement.REFUSED,
                    now=BEFORE_DEADLINE,
                )
            )
        except BaseException as error:  # reported by the test, not lost in the thread
            self.errors.append(error)
        finally:
            connection.close()


def test_override_refusal_is_kept_when_capacity_is_raised_concurrently():
    event = make_event()
    who = make_waiting_person(event)
    admin_refuses = AdminRefusesWhenRaiseWrites(event.id, who)

    # The raise locks the event, then places the waiting person. The refusal can only land
    # after the raise commits, because the raise holds the lock until then.
    with transaction.atomic():
        UpdateEventCapacityUseCase(EventRepositoryImpl(), admin_refuses).execute(
            UpdateEventCapacityCommand(event_id=event.id, capacity=6, now=AFTER_DEADLINE)
        )
    assert admin_refuses.worker is not None, "the raise never wrote an acceptance"
    admin_refuses.worker.join(timeout=5.0)

    assert admin_refuses.errors == []
    assert ParticipationRepositoryImpl().get(event.id, who).placement is Placement.REFUSED
