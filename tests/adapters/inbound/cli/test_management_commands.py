import uuid
from datetime import UTC, datetime, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.repositories.event_repository_impl import EventRepositoryImpl
from adapters.outbound.db.karaoke.repositories.participation_repository_impl import (
    ParticipationRepositoryImpl,
)
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement

pytestmark = pytest.mark.django_db

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)


def make_person(pseudo: str) -> uuid.UUID:
    person_id = uuid.uuid4()
    ParticipantModel.objects.create(
        id=person_id, fullname="Marie Curie", pseudo=pseudo, created_at=START
    )
    get_user_model().objects.create(username=str(person_id), password="x")
    return person_id


def test_make_admin_sets_staff_on_the_matching_user():
    who = make_person("marie")

    call_command("make_admin", "marie")

    assert get_user_model().objects.get(username=str(who)).is_staff is True


def test_demote_admin_takes_the_staff_flag_back():
    who = make_person("marie")
    call_command("make_admin", "marie")

    call_command("demote_admin", "marie")

    assert get_user_model().objects.get(username=str(who)).is_staff is False


def test_make_admin_matches_the_pseudo_case_insensitively():
    who = make_person("marie")

    call_command("make_admin", "MARIE")

    assert get_user_model().objects.get(username=str(who)).is_staff is True


def test_make_admin_also_verifies_the_account():
    who = make_person("marie")
    assert ParticipantModel.objects.get(id=who).verified_at is None

    call_command("make_admin", "marie")

    assert ParticipantModel.objects.get(id=who).verified_at is not None


def test_make_admin_refuses_an_unknown_pseudo():
    with pytest.raises(CommandError):
        call_command("make_admin", "nobody")


def test_place_due_events_accepts_waiting_people_whose_deadline_has_passed():
    # The command reads the real clock, so the times are relative to now.
    now = timezone.now()
    deadline = now - timedelta(hours=1)
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=now + timedelta(days=2),
        capacity=5,
        signup_deadline=deadline,
    )
    EventRepositoryImpl().add(event)
    who = make_person("marie")
    ParticipationRepositoryImpl().add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=who,
            intent=Intent.GOING,
            placement=Placement.WAITING,
            invites=0,
            signed_up_at=deadline - timedelta(days=1),
        )
    )

    call_command("place_due_events")

    placed = ParticipationRepositoryImpl().get(event.id, who)
    assert placed.placement is Placement.ACCEPTED


def test_place_due_events_also_deletes_the_guests_of_finished_events():
    from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
        ParticipantRepositoryImpl,
    )
    from domain.karaoke.entities.participant_entity import Participant, ParticipantRole

    now = timezone.now()
    finished = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=now - timedelta(days=3),
        capacity=5,
        signup_deadline=now - timedelta(days=4),
        duration_minutes=180,
    )
    EventRepositoryImpl().add(finished)
    guest = Participant(
        id=uuid.uuid4(),
        fullname="Sakura Tanaka",
        pseudo="sakura",
        created_at=now,
        role=ParticipantRole.GUEST,
    )
    ParticipantRepositoryImpl().add_guest(guest)
    ParticipationRepositoryImpl().add(
        Participation(
            id=uuid.uuid4(),
            event_id=finished.id,
            participant_id=guest.id,
            intent=Intent.GOING,
            placement=Placement.ACCEPTED,
            invites=0,
            signed_up_at=now - timedelta(days=5),
        )
    )

    call_command("place_due_events")

    assert not ParticipantModel.objects.filter(id=guest.id).exists()
