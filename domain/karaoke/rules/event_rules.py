"""Business rules for events and participations. Plain Python, no framework imports."""

from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.event_exceptions import CapacityBelowSeatsTaken, InvalidEvent
from domain.karaoke.exceptions.participation_exceptions import InvalidInvites, InviteOverflow

MAX_EVENT_MINUTES = 360  # 6 hours

MAX_CAPACITY = 20  # seats, invites included

MAX_INVITES = 3  # per participant

PARIS = ZoneInfo("Europe/Paris")

DEFAULT_START_HOUR = 18  # Saturday, Paris time


TIER_FIRST_TIME = 0  # first time, or last signed-up event ended waiting or refused


TIER_HAD_PLACE = 1  # last signed-up event ended accepted


def is_closed(event: Event, now: datetime) -> bool:
    """An event is over from its start time onwards. Closed events are hidden from participants."""
    return now >= event.starts_at


def has_ended(event: Event, now: datetime) -> bool:
    """An event is over once its whole duration has passed. Guests of a finished event may go."""
    return now >= event.starts_at + timedelta(minutes=event.duration_minutes)


def is_on_day(event: Event, day: date) -> bool:
    """True if the event starts on this day, in Paris time."""
    return event.starts_at.astimezone(PARIS).date() == day


def starts_at_on(day: date) -> datetime:
    """The karaoke of a given day starts at the default hour in Paris, as `next_event_start`."""
    return datetime(day.year, day.month, day.day, DEFAULT_START_HOUR, tzinfo=PARIS)


def check_new_event_duration(minutes: int) -> None:
    """A new karaoke night lasts at most 6 hours.

    Not an entity invariant: events stored before this limit may be longer, and must still load.
    """
    if minutes > MAX_EVENT_MINUTES:
        raise InvalidEvent(f"duration cannot be more than {MAX_EVENT_MINUTES} minutes")


def check_new_event_capacity(capacity: int) -> None:
    """A new karaoke night has at most 20 seats.

    Not an entity invariant: events stored before this limit may have more, and must still load.
    """
    if capacity > MAX_CAPACITY:
        raise InvalidEvent(f"capacity cannot be more than {MAX_CAPACITY}")


def check_capacity_covers_seats(capacity: int, seats: int) -> None:
    """A capacity cannot drop below the seats already taken: the event would be over-full."""
    if capacity < seats:
        raise CapacityBelowSeatsTaken(f"capacity cannot be less than the {seats} seats taken")


def check_new_invites(invites: int) -> None:
    """A participant brings at most 3 invites.

    Not an entity invariant: participations stored before this limit may have more, and must
    still load. Checked when the count is set, at sign-up and on change.
    """
    if invites > MAX_INVITES:
        raise InvalidInvites(f"invites cannot be more than {MAX_INVITES}")


def next_event_start(now: datetime) -> datetime:
    """The coming Saturday at 18h00 in Paris. On a Saturday at or after 18h00, the next one.

    `now` must be timezone-aware.
    """
    local = now.astimezone(PARIS)
    start = local.replace(hour=DEFAULT_START_HOUR, minute=0, second=0, microsecond=0)
    start += timedelta(days=(5 - local.weekday()) % 7)
    if start <= local:
        start += timedelta(days=7)
    return start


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
