import uuid
from datetime import UTC, datetime, timedelta

import pytest

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.repositories.django_event_repository import DjangoEventRepository
from adapters.outbound.db.karaoke.repositories.django_participant_repository import (
    DjangoParticipantRepository,
)
from adapters.outbound.db.karaoke.repositories.django_participation_repository import (
    DjangoParticipationRepository,
)
from application.karaoke.queries.events.list_event_roster_query import ListEventRosterQuery
from application.karaoke.use_cases.events.list_event_roster_use_case import ListEventRosterUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.participation_exceptions import AlreadySignedUp

pytestmark = pytest.mark.django_db

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)


def make_event(starts_at=START) -> Event:
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=starts_at,
        capacity=5,
        signup_deadline=starts_at - timedelta(days=1),
    )
    DjangoEventRepository().add(event)
    return event


def make_person(pseudo="marie") -> uuid.UUID:
    person_id = uuid.uuid4()
    ParticipantModel.objects.create(
        id=person_id, fullname="Marie Curie", pseudo=pseudo, created_at=START
    )
    return person_id


def make_participation(event, participant_id, *, signed_up_at=START, **overrides) -> Participation:
    fields = {
        "intent": Intent.GOING,
        "placement": Placement.WAITING,
        "invites": 0,
        **overrides,
    }
    return Participation(
        id=uuid.uuid4(),
        event_id=event.id,
        participant_id=participant_id,
        signed_up_at=signed_up_at,
        **fields,
    )


def test_add_then_get_returns_the_same_participation():
    event = make_event()
    who = make_person()
    repo = DjangoParticipationRepository()
    participation = make_participation(event, who, invites=2)

    repo.add(participation)

    assert repo.get(event.id, who) == participation


def test_get_returns_none_when_not_signed_up():
    assert DjangoParticipationRepository().get(make_event().id, make_person()) is None


def test_a_second_row_for_the_same_pair_is_already_signed_up():
    event = make_event()
    who = make_person()
    repo = DjangoParticipationRepository()
    repo.add(make_participation(event, who))

    with pytest.raises(AlreadySignedUp):
        repo.add(make_participation(event, who))


def test_update_changes_placement_and_invites():
    event = make_event()
    who = make_person()
    repo = DjangoParticipationRepository()
    participation = make_participation(event, who)
    repo.add(participation)

    updated = repo.get(event.id, who)
    repo.update(
        Participation(
            id=updated.id,
            event_id=updated.event_id,
            participant_id=who,
            intent=Intent.NOT_GOING,
            placement=Placement.ACCEPTED,
            invites=3,
            signed_up_at=updated.signed_up_at,
        )
    )

    stored = repo.get(event.id, who)
    assert (stored.intent, stored.placement, stored.invites) == (
        Intent.NOT_GOING,
        Placement.ACCEPTED,
        3,
    )


def test_list_for_event_is_in_sign_up_order():
    event = make_event()
    late = make_person("late")
    early = make_person("early")
    repo = DjangoParticipationRepository()
    repo.add(make_participation(event, late, signed_up_at=START + timedelta(hours=2)))
    repo.add(make_participation(event, early, signed_up_at=START + timedelta(hours=1)))

    assert [p.participant_id for p in repo.list_for_event(event.id)] == [early, late]


def test_list_for_participant_only_returns_their_own_rows():
    first = make_event(starts_at=START - timedelta(days=7))
    second = make_event()
    marie = make_person()
    other = make_person("other")
    repo = DjangoParticipationRepository()
    repo.add(make_participation(first, marie))
    repo.add(make_participation(second, marie))
    repo.add(make_participation(second, other))

    rows = repo.list_for_participant(marie)

    assert [p.event_id for p in rows] == [first.id, second.id]


def test_last_before_returns_the_latest_earlier_event():
    older = make_event(starts_at=START - timedelta(days=14))
    previous = make_event(starts_at=START - timedelta(days=7))
    who = make_person()
    repo = DjangoParticipationRepository()
    repo.add(make_participation(older, who))
    previous_row = make_participation(previous, who, placement=Placement.ACCEPTED)
    repo.add(previous_row)

    assert repo.last_before(who, START) == previous_row


def test_last_before_ignores_events_starting_at_or_after_the_given_time():
    event = make_event(starts_at=START)
    who = make_person()
    DjangoParticipationRepository().add(make_participation(event, who))

    assert DjangoParticipationRepository().last_before(who, START) is None


def test_roster_reads_a_fixed_number_of_queries(django_assert_max_num_queries):
    event = make_event()
    repo = DjangoParticipationRepository()
    for index in range(10):
        repo.add(make_participation(event, make_person(f"p{index}")))

    with django_assert_max_num_queries(3):
        roster = ListEventRosterUseCase(
            DjangoEventRepository(), repo, DjangoParticipantRepository()
        ).execute(ListEventRosterQuery(event_id=event.id))

    assert len(roster.rows) == 10
