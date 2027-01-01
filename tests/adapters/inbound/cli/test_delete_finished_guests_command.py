import uuid
from datetime import UTC, datetime, timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.repositories.event_repository_impl import EventRepositoryImpl
from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
    ParticipantRepositoryImpl,
)
from adapters.outbound.db.karaoke.repositories.participation_repository_impl import (
    ParticipationRepositoryImpl,
)
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement

pytestmark = pytest.mark.django_db


def test_command_deletes_a_guest_whose_event_is_over(capsys):
    past = timezone.now() - timedelta(days=3)
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=past,
        capacity=5,
        signup_deadline=past - timedelta(days=1),
        duration_minutes=180,
    )
    EventRepositoryImpl().add(event)
    guest = Participant(
        id=uuid.uuid4(),
        fullname="Sakura Tanaka",
        pseudo="sakura",
        created_at=datetime.now(UTC),
        role=ParticipantRole.GUEST,
    )
    ParticipantRepositoryImpl().add_guest(guest)
    ParticipationRepositoryImpl().add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=guest.id,
            intent=Intent.GOING,
            placement=Placement.ACCEPTED,
            invites=0,
            signed_up_at=past,
        )
    )

    call_command("delete_finished_guests")

    assert not ParticipantModel.objects.filter(id=guest.id).exists()
    assert "1 finished guest(s) deleted." in capsys.readouterr().out
