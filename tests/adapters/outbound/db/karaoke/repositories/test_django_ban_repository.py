import uuid
from datetime import UTC, datetime, timedelta

import pytest

from adapters.outbound.db.karaoke.models.ban_model import BanModel
from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.repositories.django_ban_repository import DjangoBanRepository
from adapters.outbound.db.karaoke.repositories.django_event_repository import DjangoEventRepository
from adapters.outbound.db.karaoke.repositories.django_participation_repository import (
    DjangoParticipationRepository,
)
from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.ban_exceptions import AlreadyBanned

pytestmark = pytest.mark.django_db

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)


def make_event() -> Event:
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=START,
        capacity=5,
        signup_deadline=START - timedelta(days=1),
    )
    DjangoEventRepository().add(event)
    return event


def make_person(pseudo="marie") -> uuid.UUID:
    person_id = uuid.uuid4()
    ParticipantModel.objects.create(
        id=person_id, fullname="Marie Curie", pseudo=pseudo, created_at=START
    )
    return person_id


def test_global_ban_is_seen_for_any_event():
    who = make_person()
    DjangoBanRepository().add(Ban(participant_id=who, event_id=None, created_at=START))

    repo = DjangoBanRepository()
    assert repo.is_globally_banned(who)
    assert repo.is_banned_from(who, make_event().id)


def test_event_ban_is_seen_only_for_that_event():
    who = make_person()
    banned_from = make_event()
    other = make_event()
    DjangoBanRepository().add(Ban(participant_id=who, event_id=banned_from.id, created_at=START))

    repo = DjangoBanRepository()
    assert repo.is_banned_from(who, banned_from.id)
    assert not repo.is_banned_from(who, other.id)
    assert not repo.is_globally_banned(who)


def test_a_second_global_ban_for_the_same_person_is_refused():
    who = make_person()
    repo = DjangoBanRepository()
    repo.add(Ban(participant_id=who, event_id=None, created_at=START))

    with pytest.raises(AlreadyBanned):
        repo.add(Ban(participant_id=who, event_id=None, created_at=START))


def test_a_second_ban_on_the_same_event_is_refused():
    who = make_person()
    event = make_event()
    repo = DjangoBanRepository()
    repo.add(Ban(participant_id=who, event_id=event.id, created_at=START))

    with pytest.raises(AlreadyBanned):
        repo.add(Ban(participant_id=who, event_id=event.id, created_at=START))


def test_remove_returns_false_when_there_was_no_ban():
    assert DjangoBanRepository().remove(make_person(), None) is False


def test_remove_lifts_only_the_ban_with_that_scope():
    who = make_person()
    event = make_event()
    repo = DjangoBanRepository()
    repo.add(Ban(participant_id=who, event_id=None, created_at=START))
    repo.add(Ban(participant_id=who, event_id=event.id, created_at=START))

    assert repo.remove(who, event.id) is True
    assert repo.is_globally_banned(who)
    assert BanModel.objects.filter(participant_id=who).count() == 1  # only the global one is left


def test_deleting_an_event_removes_its_participations_and_bans():
    event = make_event()
    who = make_person()
    DjangoParticipationRepository().add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=who,
            intent=Intent.GOING,
            placement=Placement.WAITING,
            invites=0,
            signed_up_at=START,
        )
    )
    DjangoBanRepository().add(Ban(participant_id=who, event_id=event.id, created_at=START))

    DjangoEventRepository().delete(event.id)

    assert DjangoEventRepository().get(event.id) is None
    assert DjangoParticipationRepository().list_for_event(event.id) == []
    assert not DjangoBanRepository().is_banned_from(who, event.id)
