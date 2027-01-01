import uuid
from datetime import UTC, datetime, timedelta

import pytest
from django.contrib.auth import get_user_model

from adapters.outbound.db.karaoke.models.ban_model import BanModel
from adapters.outbound.db.karaoke.models.duet_request_model import DuetRequestModel
from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.participation_model import ParticipationModel
from adapters.outbound.db.karaoke.models.song_model import SongModel
from adapters.outbound.db.karaoke.repositories.ban_repository_impl import BanRepositoryImpl
from adapters.outbound.db.karaoke.repositories.duet_request_repository_impl import (
    DuetRequestRepositoryImpl,
)
from adapters.outbound.db.karaoke.repositories.event_repository_impl import EventRepositoryImpl
from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
    ParticipantRepositoryImpl,
)
from adapters.outbound.db.karaoke.repositories.participation_repository_impl import (
    ParticipationRepositoryImpl,
)
from adapters.outbound.db.karaoke.repositories.song_repository_impl import SongRepositoryImpl
from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.entities.duet_request_entity import DuetRequest, DuetStatus
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.participant_exceptions import PseudoTaken
from domain.karaoke.rules.user_rules import UserStatusFilter

pytestmark = pytest.mark.django_db


def make_participant(pseudo):
    return Participant(
        id=uuid.uuid4(), fullname="Marie Curie", pseudo=pseudo, created_at=datetime.now(UTC)
    )


def test_add_then_find_ignores_the_case_of_the_pseudo():
    repo = ParticipantRepositoryImpl()
    participant = make_participant("Marie")
    repo.add_with_password(participant, "a" * 64)

    assert repo.find_by_pseudo("marie") == (participant, "a" * 64)


def test_find_returns_none_for_an_unknown_pseudo():
    assert ParticipantRepositoryImpl().find_by_pseudo("marie") is None


def test_duplicate_pseudo_raises_pseudo_taken_and_saves_nothing():
    repo = ParticipantRepositoryImpl()
    repo.add_with_password(make_participant("Marie"), "a" * 64)

    with pytest.raises(PseudoTaken):
        repo.add_with_password(make_participant("marie"), "b" * 64)

    assert ParticipantModel.objects.count() == 1
    assert get_user_model().objects.count() == 1


def test_add_creates_an_auth_user_named_after_the_participant_id_with_the_hash():
    participant = make_participant("marie")

    ParticipantRepositoryImpl().add_with_password(participant, "a" * 64)

    user = get_user_model().objects.get(username=str(participant.id))
    assert user.password == "a" * 64


# --- The admin user list ---

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def add_user(pseudo, *, fullname=None, age_days=0) -> uuid.UUID:
    person = Participant(
        id=uuid.uuid4(),
        fullname=fullname or pseudo.title(),
        pseudo=pseudo,
        created_at=NOW - timedelta(days=age_days),
    )
    ParticipantRepositoryImpl().add_with_password(person, "a" * 64)
    return person.id


def add_event() -> Event:
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=NOW + timedelta(days=9),
        capacity=5,
        signup_deadline=NOW + timedelta(days=8),
    )
    EventRepositoryImpl().add(event)
    return event


def sign_up(event, who, *, intent=Intent.GOING, placement=Placement.ACCEPTED) -> None:
    ParticipationRepositoryImpl().add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=who,
            intent=intent,
            placement=placement,
            invites=0,
            signed_up_at=NOW,
        )
    )


def ban(who, event=None) -> None:
    BanRepositoryImpl().add(
        Ban(participant_id=who, event_id=None if event is None else event.id, created_at=NOW)
    )


def page(**kwargs):
    kwargs = {
        "status": None,
        "event_id": None,
        "search": "",
        "role": None,
        "limit": 50,
        "offset": 0,
    } | kwargs
    repo = ParticipantRepositoryImpl()
    count_args = {k: kwargs[k] for k in ("status", "event_id", "search", "role")}
    found = repo.list_page(**kwargs)
    assert repo.count(**count_args) >= len(found)
    return [person.pseudo for person in found]


def test_list_page_returns_newest_first_and_count_gives_the_total():
    add_user("old", age_days=9)
    add_user("new", age_days=1)
    add_user("middle", age_days=5)

    assert page() == ["new", "middle", "old"]
    assert ParticipantRepositoryImpl().count(status=None, event_id=None, search="", role=None) == 3


def test_list_page_cuts_pages_with_limit_and_offset():
    for number in range(5):
        add_user(f"user{number}", age_days=number)

    assert page(limit=2, offset=0) == ["user0", "user1"]
    assert page(limit=2, offset=4) == ["user4"]
    assert page(limit=2, offset=10) == []


def test_search_matches_pseudo_or_fullname_ignoring_case_and_combines_with_status():
    event = add_event()
    sign_up(event, add_user("melodie", fullname="Anna Lopes"))
    add_user("bob", fullname="Robert MELO")

    assert sorted(page(search="melo")) == ["bob", "melodie"]
    assert page(search="LOPES") == ["melodie"]
    assert page(search="melo", status=UserStatusFilter.GOING, event_id=event.id) == ["melodie"]
    assert (
        ParticipantRepositoryImpl().count(search="melo", status=None, event_id=None, role=None) == 2
    )


def test_search_treats_percent_and_underscore_as_plain_characters():
    add_user("marie")
    add_user("a_b")

    assert page(search="%") == []
    assert page(search="a_b") == ["a_b"]


def test_each_status_finds_the_users_in_the_chosen_event_only():
    event, other = add_event(), add_event()
    sign_up(event, add_user("going"))
    sign_up(event, add_user("waiting"), placement=Placement.WAITING)
    sign_up(event, add_user("notgoing"), intent=Intent.NOT_GOING, placement=Placement.REFUSED)
    sign_up(other, add_user("elsewhere"))
    ban(add_user("eventbanned"), event)
    ban(add_user("otherban"), other)
    ban(add_user("globalban"))

    def found(status):
        return sorted(page(status=status, event_id=event.id))

    assert found(UserStatusFilter.GOING) == ["going"]
    assert found(UserStatusFilter.WAITING) == ["waiting"]
    assert found(UserStatusFilter.NOT_GOING) == ["notgoing"]
    assert found(UserStatusFilter.BANNED_FROM_EVENT) == ["eventbanned", "globalban"]


def test_globally_banned_needs_no_event_and_leaves_out_event_bans():
    add_user("free")
    ban(add_user("banned"))
    ban(add_user("eventbanned"), add_event())

    assert page(status=UserStatusFilter.GLOBALLY_BANNED) == ["banned"]


def test_unverified_needs_no_event_and_finds_only_accounts_with_no_verification_date():
    add_user("waiting")
    verified = add_user("verified")
    ParticipantRepositoryImpl().mark_verified(verified, NOW)

    assert page(status=UserStatusFilter.UNVERIFIED) == ["waiting"]


def test_an_event_status_without_an_event_finds_nobody():
    add_user("marie")

    assert page(status=UserStatusFilter.GOING, event_id=None) == []
    assert (
        ParticipantRepositoryImpl().count(
            status=UserStatusFilter.GOING, event_id=None, search="", role=None
        )
        == 0
    )


def test_a_user_with_two_matching_rows_is_listed_once():
    # A global ban and an event ban both match `banned_from_event`.
    event = add_event()
    who = add_user("marie")
    ban(who)
    ban(who, event)

    assert page(status=UserStatusFilter.BANNED_FROM_EVENT, event_id=event.id) == ["marie"]


@pytest.mark.parametrize("size", [5, 50])
def test_the_user_list_reads_a_fixed_number_of_queries(size, django_assert_max_num_queries):
    event = add_event()
    for number in range(size):
        who = add_user(f"user{number}", fullname=f"Name {number}")
        sign_up(event, who)
        if number % 2:
            ban(who, event)

    with django_assert_max_num_queries(2):
        repo = ParticipantRepositoryImpl()
        args = {
            "status": UserStatusFilter.GOING,
            "event_id": event.id,
            "search": "name",
            "role": None,
        }
        found = repo.list_page(**args, limit=size, offset=0)
        total = repo.count(**args)

    assert len(found) == total == size


def test_is_staff_follows_the_admin_role():
    who = add_user("marie")
    repo = ParticipantRepositoryImpl()
    assert repo.is_staff(who) is False

    repo.grant_staff("marie")

    assert repo.is_staff(who) is True
    assert repo.is_staff(uuid.uuid4()) is False


def test_a_role_change_raises_the_token_version_and_sets_the_role():
    who = add_user("marie")
    repo = ParticipantRepositoryImpl()
    assert repo.get_token_state(who) == (ParticipantRole.PARTICIPANT, 0)

    repo.bump_token_version(who)
    repo.grant_staff("marie")

    assert repo.get_token_state(who) == (ParticipantRole.ADMIN, 1)


def test_token_state_of_an_unknown_participant_is_none():
    assert ParticipantRepositoryImpl().get_token_state(uuid.uuid4()) is None


def test_delete_removes_the_participant_the_account_and_everything_pointing_at_them():
    repo = ParticipantRepositoryImpl()
    event = add_event()
    marie, bob = add_user("marie"), add_user("bob")
    for who in (marie, bob):
        sign_up(event, who)
    ban(marie)
    ban(marie, event)
    bobs_song = Song(
        id=uuid.uuid4(),
        event_id=event.id,
        owner_id=bob,
        provider=SongProvider.YOUTUBE,
        external_id="bob12345678",
        url="https://youtu.be/bob12345678",
        title="Bob",
        duration_seconds=200,
        added_at=NOW,
    )
    maries_song = Song(
        **{
            **bobs_song.__dict__,
            "id": uuid.uuid4(),
            "owner_id": marie,
            "external_id": "marie123456",
        }
    )
    SongRepositoryImpl().add(bobs_song)
    SongRepositoryImpl().add(maries_song)
    # Marie asks for a duet on Bob's song, and Bob on Marie's.
    for song, asker in ((bobs_song, marie), (maries_song, bob)):
        DuetRequestRepositoryImpl().add(
            DuetRequest(
                id=uuid.uuid4(),
                song_id=song.id,
                requester_id=asker,
                status=DuetStatus.PENDING,
                created_at=NOW,
            )
        )

    repo.delete(marie)

    assert repo.get_many([marie]) == {}
    assert not get_user_model().objects.filter(username=str(marie)).exists()
    assert not ParticipationModel.objects.filter(participant_id=marie).exists()
    assert not BanModel.objects.filter(participant_id=marie).exists()
    assert not SongModel.objects.filter(owner_id=marie).exists()
    assert not DuetRequestModel.objects.filter(requester_id=marie).exists()
    # Marie's song took Bob's duet request with it. Bob and his song stay.
    assert not DuetRequestModel.objects.exists()
    assert repo.get_many([bob]) != {}
    assert get_user_model().objects.filter(username=str(bob)).exists()
    assert list(SongModel.objects.values_list("id", flat=True)) == [bobs_song.id]
    assert ParticipationModel.objects.filter(participant_id=bob).count() == 1


def test_delete_of_an_unknown_participant_does_nothing():
    who = add_user("marie")

    ParticipantRepositoryImpl().delete(uuid.uuid4())

    assert ParticipantRepositoryImpl().get_many([who]) != {}


def test_lock_runs_inside_a_transaction_for_a_known_and_an_unknown_participant():
    repo = ParticipantRepositoryImpl()
    participant = make_participant("marie")
    repo.add_with_password(participant, "a" * 64)

    repo.lock(participant.id)
    repo.lock(uuid.uuid4())


def test_mark_verified_sets_the_date_once_and_the_mapper_reads_it():
    repo = ParticipantRepositoryImpl()
    participant = make_participant("Marie")
    repo.add_with_password(participant, "a" * 64)
    first = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)

    repo.mark_verified(participant.id, first)
    repo.mark_verified(participant.id, first + timedelta(days=1))

    assert repo.get_many([participant.id])[participant.id].verified_at == first


def test_saved_reset_limit_is_read_back_by_the_mapper():
    repo = ParticipantRepositoryImpl()
    participant = make_participant("Marie")
    repo.add_with_password(participant, "a" * 64)
    moment = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)

    repo.save_reset_limit(
        participant.id,
        ResetLimitState(last_requested_at=moment, window_started_at=moment, count=3),
    )

    stored = repo.get_many([participant.id])[participant.id].reset_limit
    assert stored == ResetLimitState(last_requested_at=moment, window_started_at=moment, count=3)


def test_a_new_participant_has_an_empty_reset_limit():
    repo = ParticipantRepositoryImpl()
    participant = make_participant("Marie")
    repo.add_with_password(participant, "a" * 64)

    assert repo.get_many([participant.id])[participant.id].reset_limit == ResetLimitState()


def test_set_password_hash_replaces_the_stored_hash():
    repo = ParticipantRepositoryImpl()
    participant = make_participant("Marie")
    repo.add_with_password(participant, "a" * 64)

    repo.set_password_hash(participant.id, "b" * 64)

    assert repo.find_by_pseudo("Marie")[1] == "b" * 64


def make_guest(pseudo):
    return Participant(
        id=uuid.uuid4(),
        fullname="Sakura Tanaka",
        pseudo=pseudo,
        created_at=datetime.now(UTC),
        role=ParticipantRole.GUEST,
    )


def test_guest_has_no_password():
    guest = make_guest("sakura")

    ParticipantRepositoryImpl().add_guest(guest)

    user = get_user_model().objects.get(username=str(guest.id))
    assert not user.has_usable_password()
    assert ParticipantModel.objects.get(id=guest.id).role == ParticipantRole.GUEST.value


def test_pseudo_is_rejected_when_same_role_has_it_in_another_case():
    repository = ParticipantRepositoryImpl()
    repository.add_with_password(make_participant("Marie"), "hash")
    repository.add_guest(make_guest("sakura"))

    with pytest.raises(PseudoTaken):
        repository.add_with_password(make_participant("marie"), "hash")
    with pytest.raises(PseudoTaken):
        repository.add_guest(make_guest("SAKURA"))


def test_pseudo_is_accepted_when_only_the_other_role_has_it():
    repository = ParticipantRepositoryImpl()
    repository.add_with_password(make_participant("marie"), "hash")

    repository.add_guest(make_guest("marie"))

    assert repository.find_guest_by_pseudo("MARIE") is not None
    assert repository.find_by_pseudo("marie")[0].role is ParticipantRole.PARTICIPANT


def test_find_by_pseudo_ignores_guests():
    repository = ParticipantRepositoryImpl()
    repository.add_guest(make_guest("sakura"))

    assert repository.find_by_pseudo("sakura") is None


def test_find_by_pseudo_returns_the_user_when_a_guest_shares_the_pseudo():
    repository = ParticipantRepositoryImpl()
    user = make_participant("marie")
    repository.add_with_password(user, "hash")
    repository.add_guest(make_guest("marie"))

    found, _hash = repository.find_by_pseudo("marie")

    assert found.id == user.id


def test_password_sign_in_ignores_guests():
    repository = ParticipantRepositoryImpl()
    guest = make_guest("sakura")
    repository.add_guest(guest)

    assert repository.find_by_pseudo("sakura") is None
    assert repository.grant_staff("sakura") is False
    assert repository.revoke_staff("sakura") is False
    assert repository.is_staff(guest.id) is False
    assert ParticipantModel.objects.get(id=guest.id).role == ParticipantRole.GUEST.value


def test_list_guests_returns_only_guests():
    repository = ParticipantRepositoryImpl()
    repository.add_with_password(make_participant("marie"), "hash")
    guest = make_guest("sakura")
    repository.add_guest(guest)

    assert [g.id for g in repository.list_guests()] == [guest.id]


def test_deleting_a_guest_removes_the_account_and_the_participations():
    repository = ParticipantRepositoryImpl()
    guest = make_guest("sakura")
    repository.add_guest(guest)
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=datetime(2027, 1, 10, 20, 0, tzinfo=UTC),
        capacity=5,
        signup_deadline=datetime(2027, 1, 9, 20, 0, tzinfo=UTC),
    )
    EventRepositoryImpl().add(event)
    ParticipationRepositoryImpl().add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=guest.id,
            intent=Intent.GOING,
            placement=Placement.ACCEPTED,
            invites=0,
            signed_up_at=datetime(2027, 1, 1, tzinfo=UTC),
            response_id="R1",
        )
    )

    repository.delete(guest.id)

    assert not get_user_model().objects.filter(username=str(guest.id)).exists()
    assert not ParticipationModel.objects.filter(participant_id=guest.id).exists()
