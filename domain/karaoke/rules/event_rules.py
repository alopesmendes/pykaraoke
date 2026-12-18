"""Business rules for events and participations. Plain Python, no framework imports."""

from collections.abc import Iterable, Sequence
from datetime import datetime, timedelta

from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.event_exceptions import InvalidEvent
from domain.karaoke.exceptions.participation_exceptions import InviteOverflow

MAX_EVENT_MINUTES = 360  # 6 hours


TIER_FIRST_TIME = 0  # first time, or last signed-up event ended waiting or refused


TIER_HAD_PLACE = 1  # last signed-up event ended accepted


def is_closed(event: Event, now: datetime) -> bool:
    """An event is over from its start time onwards. Closed events are hidden from participants."""
    return now >= event.starts_at


def check_new_event_duration(minutes: int) -> None:
    """A new karaoke night lasts at most 6 hours.

    Not an entity invariant: events stored before this limit may be longer, and must still load.
    """
    if minutes > MAX_EVENT_MINUTES:
        raise InvalidEvent(f"duration cannot be more than {MAX_EVENT_MINUTES} minutes")


def default_signup_deadline(starts_at: datetime) -> datetime:
    """When the admin sets no deadline: the day before the event."""
    return starts_at - timedelta(days=1)


def seats_taken(participations: Iterable[Participation]) -> int:
    """Seats used: each accepted, going participant plus their invites. Invites have no account."""
    return sum(
        1 + p.invites
        for p in participations
        if p.placement is Placement.ACCEPTED and p.intent is Intent.GOING
    )


def has_room(event: Event, *, others_seats: int, new_invites: int) -> bool:
    """True if the participant and their invites fit in the seats the others leave free."""
    return 1 + new_invites <= event.capacity - others_seats


def check_invites_fit(event: Event, *, others_seats: int, new_invites: int) -> None:
    """Refuse an invite count that does not fit. The old count is replaced, not added."""
    if not has_room(event, others_seats=others_seats, new_invites=new_invites):
        raise InviteOverflow("not enough places left for these invites")


def priority_tier(previous: Participation | None) -> int:
    """Tier A (0) is placed before tier B (1).

    `previous` is the participant's participation in the last event they signed up to.
    """
    if previous is None or previous.placement is not Placement.ACCEPTED:
        return TIER_FIRST_TIME
    return TIER_HAD_PLACE


def order_for_placement(
    entries: Sequence[tuple[Participation, int]],
) -> list[Participation]:
    """Order participations for placement: lower tier first, then first come by sign-up time."""
    return [p for p, _tier in sorted(entries, key=lambda e: (e[1], e[0].signed_up_at))]
