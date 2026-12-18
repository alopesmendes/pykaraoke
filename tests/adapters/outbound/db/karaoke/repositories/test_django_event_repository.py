import uuid
from datetime import UTC, datetime, timedelta

import pytest
from django.db import IntegrityError, transaction

from adapters.outbound.db.karaoke.models.event_model import EventModel
from adapters.outbound.db.karaoke.repositories.django_event_repository import DjangoEventRepository
from domain.karaoke.entities.event_entity import Event

pytestmark = pytest.mark.django_db

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)


def make_event(*, starts_at=START, capacity=5, title="Karaoke") -> Event:
    return Event(
        id=uuid.uuid4(),
        title=title,
        place="Chez Marie",
        starts_at=starts_at,
        capacity=capacity,
        signup_deadline=starts_at - timedelta(days=1),
    )


def test_add_then_get_returns_the_same_event():
    repo = DjangoEventRepository()
    event = make_event()

    repo.add(event)

    assert repo.get(event.id) == event


def test_get_returns_none_for_an_unknown_id():
    assert DjangoEventRepository().get(uuid.uuid4()) is None


def test_list_all_is_ordered_by_start_time():
    repo = DjangoEventRepository()
    later = make_event(starts_at=START + timedelta(days=7))
    earlier = make_event(starts_at=START)
    repo.add(later)
    repo.add(earlier)

    assert [e.id for e in repo.list_all()] == [earlier.id, later.id]


def test_get_many_returns_only_the_requested_events():
    repo = DjangoEventRepository()
    wanted = make_event()
    other = make_event(starts_at=START + timedelta(days=1))
    repo.add(wanted)
    repo.add(other)

    assert repo.get_many([wanted.id, uuid.uuid4()]) == {wanted.id: wanted}


def test_database_refuses_a_capacity_below_one():
    with pytest.raises(IntegrityError), transaction.atomic():
        EventModel.objects.create(
            title="Karaoke", place="Bar", starts_at=START, capacity=0, signup_deadline=START
        )
