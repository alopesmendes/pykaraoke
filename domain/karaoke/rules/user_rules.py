import uuid
from enum import StrEnum

from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.participant_exceptions import CannotDeleteSelf, CannotDeleteStaff
from domain.karaoke.rules.dashboard_rules import signup_status


class UserStatusFilter(StrEnum):
    """What the admin's user list can be narrowed to.

    `GLOBALLY_BANNED` and `UNVERIFIED` are about the site, so they need no event. The rest do.
    """

    GOING = "going"
    NOT_GOING = "not_going"
    WAITING = "waiting"
    BANNED_FROM_EVENT = "banned_from_event"
    GLOBALLY_BANNED = "globally_banned"
    UNVERIFIED = "unverified"


class UserEventStatus(StrEnum):
    """Where one user stands in one event, as a single value for the admin's list."""

    GOING = "going"
    WAITING = "waiting"
    NOT_GOING = "not_going"
    REFUSED = "refused"
    BANNED = "banned"
    NOT_SIGNED_UP = "not_signed_up"


def event_status(
    *, participation: Participation | None, banned_from_event: bool
) -> UserEventStatus:
    """A ban wins over the sign-up. `banned_from_event` is true for an event ban or a global one."""
    if banned_from_event:
        return UserEventStatus.BANNED
    if participation is None:
        return UserEventStatus.NOT_SIGNED_UP
    return UserEventStatus(signup_status(participation).value)


def needs_event(status: UserStatusFilter) -> bool:
    return status not in (UserStatusFilter.GLOBALLY_BANNED, UserStatusFilter.UNVERIFIED)


def counts_as_karaoke(participation: Participation) -> bool:
    """A karaoke the user is going to: they said yes and hold a seat."""
    return participation.intent is Intent.GOING and participation.placement is Placement.ACCEPTED


def matches_status(
    status: UserStatusFilter,
    *,
    participation: Participation | None,
    banned_from_event: bool,
    globally_banned: bool,
    verified: bool,
) -> bool:
    """Does a user, seen through one event, match this filter?

    `participation` is theirs in the chosen event, if any. `banned_from_event` is true for a
    ban on that event or a global one, as `BanRepository.is_banned_from` answers. `verified` is
    whether the account has a verification date.
    """
    if status is UserStatusFilter.UNVERIFIED:
        return not verified
    if status is UserStatusFilter.GLOBALLY_BANNED:
        return globally_banned
    if status is UserStatusFilter.BANNED_FROM_EVENT:
        return banned_from_event or globally_banned
    if participation is None:
        return False
    if status is UserStatusFilter.GOING:
        return counts_as_karaoke(participation)
    if status is UserStatusFilter.WAITING:
        return participation.intent is Intent.GOING and participation.placement is Placement.WAITING
    return participation.intent is Intent.NOT_GOING


def check_can_delete(*, target_id: uuid.UUID, caller_id: uuid.UUID, target_is_staff: bool) -> None:
    """An admin can delete neither themselves nor another admin, so the site is never locked out."""
    if target_id == caller_id:
        raise CannotDeleteSelf(str(target_id))
    if target_is_staff:
        raise CannotDeleteStaff(str(target_id))
