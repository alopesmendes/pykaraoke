import uuid
from datetime import UTC, datetime

import pytest

from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.participant_exceptions import CannotDeleteSelf, CannotDeleteStaff
from domain.karaoke.rules.user_rules import (
    UserEventStatus,
    UserStatusFilter,
    check_can_delete,
    counts_as_karaoke,
    event_status,
    matches_status,
    needs_event,
)


def participation(intent: Intent, placement: Placement) -> Participation:
    return Participation(
        id=uuid.uuid4(),
        event_id=uuid.uuid4(),
        participant_id=uuid.uuid4(),
        intent=intent,
        placement=placement,
        invites=0,
        signed_up_at=datetime(2027, 1, 1, tzinfo=UTC),
    )


GOING_ACCEPTED = participation(Intent.GOING, Placement.ACCEPTED)
GOING_WAITING = participation(Intent.GOING, Placement.WAITING)
GOING_REFUSED = participation(Intent.GOING, Placement.REFUSED)
NOT_GOING = participation(Intent.NOT_GOING, Placement.REFUSED)


def match(status, row, *, banned_from_event=False, globally_banned=False, verified=True) -> bool:
    return matches_status(
        status,
        participation=row,
        banned_from_event=banned_from_event,
        globally_banned=globally_banned,
        verified=verified,
    )


def test_going_matches_an_accepted_going_participation_only():
    assert match(UserStatusFilter.GOING, GOING_ACCEPTED)
    assert not match(UserStatusFilter.GOING, GOING_WAITING)
    assert not match(UserStatusFilter.GOING, GOING_REFUSED)
    assert not match(UserStatusFilter.GOING, NOT_GOING)
    assert not match(UserStatusFilter.GOING, None)


def test_waiting_matches_a_going_participation_placed_on_the_waiting_list():
    assert match(UserStatusFilter.WAITING, GOING_WAITING)
    assert not match(UserStatusFilter.WAITING, GOING_ACCEPTED)
    assert not match(UserStatusFilter.WAITING, participation(Intent.NOT_GOING, Placement.WAITING))
    assert not match(UserStatusFilter.WAITING, None)


def test_not_going_matches_a_participation_with_that_intent():
    assert match(UserStatusFilter.NOT_GOING, NOT_GOING)
    assert not match(UserStatusFilter.NOT_GOING, GOING_ACCEPTED)
    assert not match(UserStatusFilter.NOT_GOING, None)


def test_banned_from_event_matches_an_event_ban():
    assert match(UserStatusFilter.BANNED_FROM_EVENT, None, banned_from_event=True)
    assert not match(UserStatusFilter.BANNED_FROM_EVENT, GOING_ACCEPTED)


def test_banned_from_event_also_matches_a_global_ban():
    # The repository answers `banned_from_event` for a global ban too, as BanRepository does.
    assert match(
        UserStatusFilter.BANNED_FROM_EVENT, None, banned_from_event=True, globally_banned=True
    )
    assert match(UserStatusFilter.BANNED_FROM_EVENT, None, globally_banned=True)


def test_globally_banned_ignores_the_participation_and_the_event_ban():
    assert match(UserStatusFilter.GLOBALLY_BANNED, None, globally_banned=True)
    assert not match(UserStatusFilter.GLOBALLY_BANNED, GOING_ACCEPTED, banned_from_event=True)


def test_unverified_matches_an_account_with_no_verification_date():
    assert match(UserStatusFilter.UNVERIFIED, None, verified=False)
    assert not match(UserStatusFilter.UNVERIFIED, None, verified=True)


def test_unverified_ignores_the_participation_and_the_bans():
    assert match(
        UserStatusFilter.UNVERIFIED, GOING_ACCEPTED, banned_from_event=True, verified=False
    )


def test_only_the_site_wide_statuses_work_without_an_event():
    site_wide = {UserStatusFilter.GLOBALLY_BANNED, UserStatusFilter.UNVERIFIED}
    assert not any(needs_event(s) for s in site_wide)
    assert all(needs_event(s) for s in UserStatusFilter if s not in site_wide)


def test_a_karaoke_is_an_accepted_going_participation():
    assert counts_as_karaoke(GOING_ACCEPTED)
    assert not any(counts_as_karaoke(p) for p in (GOING_WAITING, GOING_REFUSED, NOT_GOING))


def test_a_regular_user_can_be_deleted_by_another_admin():
    check_can_delete(target_id=uuid.uuid4(), caller_id=uuid.uuid4(), target_is_staff=False)


def test_deleting_oneself_is_refused():
    me = uuid.uuid4()
    with pytest.raises(CannotDeleteSelf):
        check_can_delete(target_id=me, caller_id=me, target_is_staff=True)


def test_deleting_another_admin_is_refused():
    with pytest.raises(CannotDeleteStaff):
        check_can_delete(target_id=uuid.uuid4(), caller_id=uuid.uuid4(), target_is_staff=True)


@pytest.mark.parametrize(
    ("row", "banned", "expected"),
    [
        (GOING_ACCEPTED, False, UserEventStatus.GOING),
        (GOING_WAITING, False, UserEventStatus.WAITING),
        (GOING_REFUSED, False, UserEventStatus.REFUSED),
        (NOT_GOING, False, UserEventStatus.NOT_GOING),
        (None, False, UserEventStatus.NOT_SIGNED_UP),
        (GOING_ACCEPTED, True, UserEventStatus.BANNED),
        (NOT_GOING, True, UserEventStatus.BANNED),
        (None, True, UserEventStatus.BANNED),
    ],
)
def test_event_status_is_one_value_and_a_ban_wins_over_the_sign_up(row, banned, expected):
    assert event_status(participation=row, banned_from_event=banned) is expected
