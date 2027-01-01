import uuid

import pytest

from application.karaoke.queries.users.list_users_query import ListUsersQuery
from application.karaoke.use_cases.users.list_users_use_case import ListUsersUseCase
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.event_exceptions import EventNotFound
from domain.karaoke.rules.user_rules import UserStatusFilter
from tests.fakes.builders.playlist_builders import START, add_event, seat
from tests.fakes.builders.user_builders import add_user, ban


@pytest.fixture
def list_users(events, participants, participations, bans):
    use_case = ListUsersUseCase(events, participants, participations, bans)
    return use_case.execute


def pseudos(page):
    return [row.pseudo for row in page.items]


def test_users_come_newest_first_with_the_total(list_users, participants):
    add_user(participants, "old", age_days=30)
    add_user(participants, "new", age_days=1)
    add_user(participants, "middle", age_days=10)

    page = list_users(ListUsersQuery())

    assert pseudos(page) == ["new", "middle", "old"]
    assert (page.count, page.page, page.page_size) == (3, 1, 20)


def test_a_row_carries_pseudo_fullname_and_creation_date(list_users, participants):
    add_user(participants, "marie", fullname="Marie Curie", age_days=3)

    (row,) = list_users(ListUsersQuery()).items

    assert (row.pseudo, row.fullname) == ("marie", "Marie Curie")
    assert row.created_at is not None


def test_a_page_holds_page_size_users_and_the_next_page_the_rest(list_users, participants):
    for number in range(5):
        add_user(participants, f"user{number}", age_days=number)

    first = list_users(ListUsersQuery(page=1, page_size=2))
    third = list_users(ListUsersQuery(page=3, page_size=2))

    assert pseudos(first) == ["user0", "user1"]
    assert pseudos(third) == ["user4"]
    assert first.count == third.count == 5


def test_a_page_past_the_last_is_empty_and_count_still_gives_the_total(list_users, participants):
    add_user(participants, "marie")

    page = list_users(ListUsersQuery(page=9, page_size=5))

    assert (page.items, page.count) == ([], 1)


def test_karaoke_count_only_counts_events_the_user_is_going_to(
    list_users, events, participants, participations
):
    who = add_user(participants, "marie")
    for placement, intent in [
        (Placement.ACCEPTED, Intent.GOING),
        (Placement.ACCEPTED, Intent.GOING),
        (Placement.WAITING, Intent.GOING),
        (Placement.REFUSED, Intent.NOT_GOING),
    ]:
        seat(participations, add_event(events), who, intent=intent, placement=placement)
    add_user(participants, "bob")

    rows = {row.pseudo: row for row in list_users(ListUsersQuery()).items}

    assert rows["marie"].karaoke_count == 2
    assert rows["bob"].karaoke_count == 0


def test_a_globally_banned_user_is_flagged_but_an_event_ban_is_not(
    list_users, events, participants, bans
):
    event = add_event(events)
    banned = add_user(participants, "banned")
    event_banned = add_user(participants, "eventbanned")
    ban(bans, banned)
    ban(bans, event_banned, event)

    rows = {row.pseudo: row.is_globally_banned for row in list_users(ListUsersQuery()).items}

    assert rows == {"banned": True, "eventbanned": False}


def test_search_matches_pseudo_or_fullname_ignoring_case(list_users, participants):
    add_user(participants, "melodie", fullname="Anna Lopes")
    add_user(participants, "bob", fullname="Robert MELO")
    add_user(participants, "zed", fullname="Zed Zed")

    assert sorted(pseudos(list_users(ListUsersQuery(search="MELO")))) == ["bob", "melodie"]
    assert pseudos(list_users(ListUsersQuery(search="  lopes  "))) == ["melodie"]


def test_status_filters_one_event_and_search_narrows_further(
    list_users, events, participants, participations
):
    event = add_event(events)
    for pseudo in ("anna", "annabel", "bob"):
        seat(participations, event, add_user(participants, pseudo))

    page = list_users(
        ListUsersQuery(status=UserStatusFilter.GOING, event_id=event.id, search="ann")
    )

    assert sorted(pseudos(page)) == ["anna", "annabel"]
    assert page.count == 2


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (UserStatusFilter.GOING, ["going"]),
        (UserStatusFilter.WAITING, ["waiting"]),
        (UserStatusFilter.NOT_GOING, ["notgoing"]),
        (UserStatusFilter.BANNED_FROM_EVENT, ["eventbanned", "globalban"]),
    ],
)
def test_each_status_finds_its_users_in_the_chosen_event(
    status, expected, list_users, events, participants, participations, bans
):
    event, other = add_event(events), add_event(events)
    seat(participations, event, add_user(participants, "going"))
    seat(participations, event, add_user(participants, "waiting"), placement=Placement.WAITING)
    seat(
        participations,
        event,
        add_user(participants, "notgoing"),
        intent=Intent.NOT_GOING,
        placement=Placement.REFUSED,
    )
    ban(bans, add_user(participants, "eventbanned"), event)
    ban(bans, add_user(participants, "otherban"), other)
    ban(bans, add_user(participants, "globalban"))

    page = list_users(ListUsersQuery(status=status, event_id=event.id))

    assert sorted(pseudos(page)) == expected


def test_globally_banned_works_without_an_event(list_users, events, participants, bans):
    add_user(participants, "free")
    ban(bans, add_user(participants, "banned"))
    ban(bans, add_user(participants, "eventbanned"), add_event(events))

    page = list_users(ListUsersQuery(status=UserStatusFilter.GLOBALLY_BANNED))

    assert pseudos(page) == ["banned"]


def test_unverified_works_without_an_event_and_counts_only_those_accounts(list_users, participants):
    add_user(participants, "waiting", age_days=1)
    verified = add_user(participants, "verified", age_days=2)
    participants.mark_verified(verified, START)

    page = list_users(ListUsersQuery(status=UserStatusFilter.UNVERIFIED))

    assert pseudos(page) == ["waiting"]
    assert page.count == 1


def test_globally_banned_with_an_unknown_event_is_refused(list_users, participants, bans):
    ban(bans, add_user(participants, "banned"))

    with pytest.raises(EventNotFound):
        list_users(ListUsersQuery(status=UserStatusFilter.GLOBALLY_BANNED, event_id=uuid.uuid4()))


@pytest.mark.parametrize(
    "status",
    [
        UserStatusFilter.GOING,
        UserStatusFilter.NOT_GOING,
        UserStatusFilter.WAITING,
        UserStatusFilter.BANNED_FROM_EVENT,
    ],
)
def test_an_event_status_without_an_event_gives_an_empty_page(status, list_users, participants):
    add_user(participants, "marie")

    page = list_users(ListUsersQuery(status=status, event_id=None))

    assert (page.items, page.count) == ([], 0)


def test_an_event_status_for_an_unknown_event_is_refused(list_users, participants):
    add_user(participants, "marie")

    with pytest.raises(EventNotFound):
        list_users(ListUsersQuery(status=UserStatusFilter.GOING, event_id=uuid.uuid4()))


def test_an_unknown_event_is_refused_even_without_a_status(list_users, participants):
    add_user(participants, "marie")

    with pytest.raises(EventNotFound):
        list_users(ListUsersQuery(event_id=uuid.uuid4()))


def test_rows_carry_no_event_status_when_no_event_is_chosen(list_users, participants):
    add_user(participants, "marie")

    (row,) = list_users(ListUsersQuery()).items

    assert row.event_status is None


def test_rows_carry_the_status_for_the_chosen_event_with_no_status_filter(
    list_users, events, participants, participations, bans
):
    event, other = add_event(events), add_event(events)
    seat(participations, event, add_user(participants, "going"))
    seat(participations, event, add_user(participants, "waiting"), placement=Placement.WAITING)
    seat(
        participations,
        event,
        add_user(participants, "refused"),
        placement=Placement.REFUSED,
    )
    seat(
        participations,
        event,
        add_user(participants, "notgoing"),
        intent=Intent.NOT_GOING,
        placement=Placement.REFUSED,
    )
    seat(participations, other, add_user(participants, "elsewhere"))
    add_user(participants, "nobody")
    ban(bans, add_user(participants, "eventbanned"), event)
    ban(bans, add_user(participants, "otherban"), other)
    ban(bans, add_user(participants, "globalban"))

    rows = {
        row.pseudo: row.event_status.value
        for row in list_users(ListUsersQuery(event_id=event.id)).items
    }

    assert rows == {
        "going": "going",
        "waiting": "waiting",
        "refused": "refused",
        "notgoing": "not_going",
        "elsewhere": "not_signed_up",
        "nobody": "not_signed_up",
        "eventbanned": "banned",
        "otherban": "not_signed_up",
        "globalban": "banned",
    }


def test_the_event_status_also_comes_with_a_status_filter(
    list_users, events, participants, participations, bans
):
    event = add_event(events)
    seat(participations, event, add_user(participants, "going"))
    ban(bans, add_user(participants, "banned"))

    going = list_users(ListUsersQuery(status=UserStatusFilter.GOING, event_id=event.id))
    banned = list_users(ListUsersQuery(status=UserStatusFilter.GLOBALLY_BANNED, event_id=event.id))

    assert [(r.pseudo, r.event_status.value) for r in going.items] == [("going", "going")]
    assert [(r.pseudo, r.event_status.value) for r in banned.items] == [("banned", "banned")]


def test_a_row_says_whether_the_account_is_verified(list_users, participants):
    verified = add_user(participants, "verified", age_days=1)
    add_user(participants, "waiting", age_days=2)
    participants.mark_verified(verified, START)

    page = list_users(ListUsersQuery())

    assert {row.pseudo: row.is_verified for row in page.items} == {
        "verified": True,
        "waiting": False,
    }


def test_a_row_carries_the_role_of_the_participant(list_users, participants):
    add_user(participants, "ada", role=ParticipantRole.ADMIN)

    (row,) = list_users(ListUsersQuery()).items

    assert row.role is ParticipantRole.ADMIN


def test_role_narrows_the_list_and_the_count(list_users, participants):
    add_user(participants, "ada", role=ParticipantRole.ADMIN)
    add_user(participants, "bob")

    page = list_users(ListUsersQuery(role=ParticipantRole.ADMIN))

    assert pseudos(page) == ["ada"]
    assert page.count == 1
