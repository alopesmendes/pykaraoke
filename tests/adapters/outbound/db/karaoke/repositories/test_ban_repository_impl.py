import uuid
from datetime import UTC, datetime, timedelta

import pytest

from adapters.outbound.db.karaoke.models.ban_model import BanModel
from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.repositories.ban_repository_impl import BanRepositoryImpl
from adapters.outbound.db.karaoke.repositories.event_repository_impl import EventRepositoryImpl
from adapters.outbound.db.karaoke.repositories.participation_repository_impl import (
    ParticipationRepositoryImpl,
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
    EventRepositoryImpl().add(event)
    return event


def make_person(pseudo="marie") -> uuid.UUID:
    person_id = uuid.uuid4()
    ParticipantModel.objects.create(
        id=person_id, fullname="Marie Curie", pseudo=pseudo, created_at=START
    )
    return person_id


def test_global_ban_is_seen_for_any_event():
    who = make_person()
    BanRepositoryImpl().add(Ban(participant_id=who, event_id=None, created_at=START))

    repo = BanRepositoryImpl()
    assert repo.is_globally_banned(who)
    assert repo.is_banned_from(who, make_event().id)


def test_event_ban_is_seen_only_for_that_event():
    who = make_person()
    banned_from = make_event()
    other = make_event()
    BanRepositoryImpl().add(Ban(participant_id=who, event_id=banned_from.id, created_at=START))

    repo = BanRepositoryImpl()
    assert repo.is_banned_from(who, banned_from.id)
    assert not repo.is_banned_from(who, other.id)
    assert not repo.is_globally_banned(who)


def test_a_second_global_ban_for_the_same_person_is_refused():
    who = make_person()
    repo = BanRepositoryImpl()
    repo.add(Ban(participant_id=who, event_id=None, created_at=START))

    with pytest.raises(AlreadyBanned):
        repo.add(Ban(participant_id=who, event_id=None, created_at=START))


def test_a_second_ban_on_the_same_event_is_refused():
    who = make_person()
    event = make_event()
    repo = BanRepositoryImpl()
    repo.add(Ban(participant_id=who, event_id=event.id, created_at=START))

    with pytest.raises(AlreadyBanned):
        repo.add(Ban(participant_id=who, event_id=event.id, created_at=START))


def test_remove_returns_false_when_there_was_no_ban():
    assert BanRepositoryImpl().remove(make_person(), None) is False


def test_remove_lifts_only_the_ban_with_that_scope():
    who = make_person()
    event = make_event()
    repo = BanRepositoryImpl()
    repo.add(Ban(participant_id=who, event_id=None, created_at=START))
    repo.add(Ban(participant_id=who, event_id=event.id, created_at=START))

    assert repo.remove(who, event.id) is True
    assert repo.is_globally_banned(who)
    assert BanModel.objects.filter(participant_id=who).count() == 1  # only the global one is left


def test_deleting_an_event_removes_its_participations_and_bans():
    event = make_event()
    who = make_person()
    ParticipationRepositoryImpl().add(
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
    BanRepositoryImpl().add(Ban(participant_id=who, event_id=event.id, created_at=START))

    EventRepositoryImpl().delete(event.id)

    assert EventRepositoryImpl().get(event.id) is None
    assert ParticipationRepositoryImpl().list_for_event(event.id) == []
    assert not BanRepositoryImpl().is_banned_from(who, event.id)


def test_list_for_participants_returns_global_and_event_bans_of_these_people_only(
    django_assert_num_queries,
):
    repo = BanRepositoryImpl()
    marie, bob, other = make_person("marie"), make_person("bob"), make_person("other")
    event = make_event()
    repo.add(Ban(participant_id=marie, event_id=None, created_at=START))
    repo.add(Ban(participant_id=marie, event_id=event.id, created_at=START))
    repo.add(Ban(participant_id=bob, event_id=event.id, created_at=START))
    repo.add(Ban(participant_id=other, event_id=None, created_at=START))

    with django_assert_num_queries(1):
        found = repo.list_for_participants([marie, bob])

    assert {(b.participant_id, b.event_id) for b in found} == {
        (marie, None),
        (marie, event.id),
        (bob, event.id),
    }
    assert len(found) == 3
    assert repo.list_for_participants([]) == []


def test_list_all_returns_global_and_event_bans_in_one_query(django_assert_num_queries):
    repo = BanRepositoryImpl()
    marie, bob = make_person("marie"), make_person("bob")
    event = make_event()
    repo.add(Ban(participant_id=marie, event_id=None, created_at=START))
    repo.add(Ban(participant_id=marie, event_id=event.id, created_at=START))
    repo.add(Ban(participant_id=bob, event_id=event.id, created_at=START))

    with django_assert_num_queries(1):
        found = repo.list_all()

    assert {(b.participant_id, b.event_id) for b in found} == {
        (marie, None),
        (marie, event.id),
        (bob, event.id),
    }
    assert len(found) == 3


def test_list_all_is_empty_without_bans():
    assert BanRepositoryImpl().list_all() == []
