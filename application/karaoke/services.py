import logging
import uuid
from dataclasses import dataclass, replace
from datetime import UTC, datetime

from application.karaoke.interfaces import (
    BanRepository,
    EventRepository,
    ParticipantRepository,
    ParticipationRepository,
    PasswordHasher,
    TokenIssuer,
    TokenPair,
)
from domain.karaoke.entities import (
    Ban,
    Event,
    Intent,
    Participant,
    Participation,
    Placement,
    check_password_length,
    check_password_strength,
)
from domain.karaoke.exceptions import (
    AlreadySignedUp,
    BannedFromEvent,
    BanNotFound,
    EventClosed,
    EventNotFound,
    EventStarted,
    InvalidCredentials,
    InvalidInvites,
    ParticipationNotFound,
)
from domain.karaoke.rules import (
    check_event_schedule,
    check_invites_fit,
    default_signup_deadline,
    has_room,
    is_closed,
    order_for_placement,
    priority_tier,
    seats_taken,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SignUpResult:
    participant: Participant
    tokens: TokenPair


def sign_up(
    participants: ParticipantRepository,
    hasher: PasswordHasher,
    issuer: TokenIssuer,
    *,
    fullname: str,
    pseudo: str,
    password: str,
) -> SignUpResult:
    check_password_length(password)
    check_password_strength(password)
    participant = Participant(
        id=uuid.uuid4(),
        fullname=fullname,
        pseudo=pseudo,
        created_at=datetime.now(UTC),
    )
    participants.add_with_password(participant, hasher.hash(password))
    return SignUpResult(participant=participant, tokens=issuer.issue(participant.id))


def sign_in(
    participants: ParticipantRepository,
    hasher: PasswordHasher,
    issuer: TokenIssuer,
    bans: BanRepository,
    *,
    pseudo: str,
    password: str,
) -> TokenPair:
    found = participants.find_by_pseudo(pseudo)
    if found is None:
        # Hash anyway, so an unknown pseudo takes as long as a wrong password.
        hasher.hash(password)
        raise InvalidCredentials("invalid pseudo or password")
    participant, password_hash = found
    if not hasher.verify(password, password_hash):
        raise InvalidCredentials("invalid pseudo or password")
    # A globally banned person gets the same answer as a wrong password.
    if bans.is_globally_banned(participant.id):
        raise InvalidCredentials("invalid pseudo or password")
    return issuer.issue(participant.id)


# ---------------------------------------------------------------------------
# Events and participation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RosterRow:
    participant_id: uuid.UUID
    pseudo: str
    fullname: str
    intent: Intent
    placement: Placement
    invites: int
    signed_up_at: datetime


@dataclass(frozen=True)
class EventRoster:
    event: Event
    rows: list[RosterRow]
    seats_taken: int

    @property
    def capacity(self) -> int:
        return self.event.capacity


@dataclass(frozen=True)
class HistoryEntry:
    event_id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    intent: Intent
    placement: Placement
    invites: int


def _event_or_404(events: EventRepository, event_id: uuid.UUID) -> Event:
    event = events.get(event_id)
    if event is None:
        raise EventNotFound(str(event_id))
    return event


def _open_event(events: EventRepository, event_id: uuid.UUID, now: datetime) -> Event:
    event = _event_or_404(events, event_id)
    if is_closed(event, now):
        raise EventClosed(str(event_id))
    return event


def _place_waiting(
    events: EventRepository, event: Event, participations: ParticipationRepository
) -> None:
    """Accept waiting, going participants in priority order while seats are left.

    A participant too big for the seats left is skipped, and smaller ones after them can still
    take a place. Runs at the deadline, and again whenever a seat may have freed up.
    """
    events.lock(event.id)
    rows = participations.list_for_event(event.id)
    used = seats_taken(rows)
    waiting = [p for p in rows if p.placement is Placement.WAITING and p.intent is Intent.GOING]
    entries = [
        (p, priority_tier(participations.last_before(p.participant_id, event.starts_at)))
        for p in waiting
    ]
    for p in order_for_placement(entries):
        if has_room(event, others_seats=used, new_invites=p.invites):
            participations.update(replace(p, placement=Placement.ACCEPTED))
            used += 1 + p.invites


def create_event(
    events: EventRepository,
    *,
    title: str,
    place: str,
    starts_at: datetime,
    capacity: int,
    signup_deadline: datetime | None = None,
) -> Event:
    deadline = default_signup_deadline(starts_at) if signup_deadline is None else signup_deadline
    check_event_schedule(capacity=capacity, starts_at=starts_at, signup_deadline=deadline)
    event = Event(
        id=uuid.uuid4(),
        title=title,
        place=place,
        starts_at=starts_at,
        capacity=capacity,
        signup_deadline=deadline,
    )
    events.add(event)
    return event


def sign_up_to_event(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    invites: int,
    now: datetime,
) -> Participation:
    events.lock(event_id)
    event = _open_event(events, event_id, now)
    if bans.is_banned_from(participant_id, event_id):
        raise BannedFromEvent(str(event_id))
    if participations.get(event_id, participant_id) is not None:
        raise AlreadySignedUp(str(event_id))
    if invites < 0:
        raise InvalidInvites("invites cannot be negative")

    if now < event.signup_deadline:
        # Placed in priority order by place_event at the deadline.
        placement = Placement.WAITING
    else:
        rows = participations.list_for_event(event_id)
        fits = has_room(event, others_seats=seats_taken(rows), new_invites=invites)
        placement = Placement.ACCEPTED if fits else Placement.WAITING

    participation = Participation(
        id=uuid.uuid4(),
        event_id=event_id,
        participant_id=participant_id,
        intent=Intent.GOING,
        placement=placement,
        invites=invites,
        signed_up_at=now,
    )
    participations.add(participation)
    return participation


def update_participation(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
    intent: Intent | None = None,
    invites: int | None = None,
) -> Participation:
    events.lock(event_id)
    event = _open_event(events, event_id, now)
    if bans.is_banned_from(participant_id, event_id):
        raise BannedFromEvent(str(event_id))
    current = participations.get(event_id, participant_id)
    if current is None:
        raise ParticipationNotFound(str(event_id))

    new_intent = current.intent if intent is None else intent
    new_invites = current.invites if invites is None else invites
    if new_invites < 0:
        raise InvalidInvites("invites cannot be negative")
    if new_intent is Intent.GOING and current.placement is Placement.ACCEPTED:
        others = [
            p for p in participations.list_for_event(event_id) if p.participant_id != participant_id
        ]
        check_invites_fit(event, others_seats=seats_taken(others), new_invites=new_invites)

    participations.update(replace(current, intent=new_intent, invites=new_invites))
    if now >= event.signup_deadline:
        _place_waiting(events, event, participations)
    updated = participations.get(event_id, participant_id)
    if updated is None:
        raise ParticipationNotFound(str(event_id))
    return updated


def ban_participant(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    issuer: TokenIssuer,
    *,
    participant_id: uuid.UUID,
    event_id: uuid.UUID | None,
    now: datetime,
) -> Ban:
    """Ban a participant from every event (event_id None) or from one event.

    The ban removes their seats in the affected upcoming events. A global ban also revokes their
    refresh tokens. The next waiting person is promoted after the deadline, as for a not-going.
    """
    if event_id is not None:
        _event_or_404(events, event_id)
    ban = Ban(participant_id=participant_id, event_id=event_id, created_at=now)
    bans.add(ban)

    if event_id is None:
        issuer.revoke_all(participant_id)
        rows = participations.list_for_participant(participant_id)
    else:
        row = participations.get(event_id, participant_id)
        rows = [] if row is None else [row]

    affected: list[Event] = []
    for row in rows:
        event = events.get(row.event_id)
        if event is None or is_closed(event, now):
            continue
        participations.update(replace(row, intent=Intent.NOT_GOING, placement=Placement.REFUSED))
        affected.append(event)
    for event in affected:
        if now >= event.signup_deadline:
            _place_waiting(events, event, participations)
    return ban


def unban_participant(
    bans: BanRepository,
    *,
    participant_id: uuid.UUID,
    event_id: uuid.UUID | None,
) -> None:
    """Lift a ban. Past placements are not restored."""
    if not bans.remove(participant_id, event_id):
        raise BanNotFound(str(participant_id))


def delete_event(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    *,
    event_id: uuid.UUID,
    now: datetime,
) -> None:
    """Hard delete, before the event starts. Its participations and bans go with it."""
    event = _event_or_404(events, event_id)
    if is_closed(event, now):
        raise EventStarted(str(event_id))
    participations.delete_for_event(event_id)
    bans.delete_for_event(event_id)
    events.delete(event_id)


def is_globally_banned(bans: BanRepository, participant_id: uuid.UUID) -> bool:
    """Used on every participant request, so a token issued before a ban stops working."""
    return bans.is_globally_banned(participant_id)


def place_event(
    events: EventRepository,
    participations: ParticipationRepository,
    *,
    event_id: uuid.UUID,
) -> None:
    _place_waiting(events, _event_or_404(events, event_id), participations)


def place_due_events(
    events: EventRepository,
    participations: ParticipationRepository,
    *,
    now: datetime,
) -> None:
    """Run placement for every open event whose sign-up deadline has passed."""
    for event in events.list_all():
        if now >= event.signup_deadline and not is_closed(event, now):
            _place_waiting(events, event, participations)


def override_placement(
    events: EventRepository,
    participations: ParticipationRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    placement: Placement,
) -> Participation:
    _event_or_404(events, event_id)
    current = participations.get(event_id, participant_id)
    if current is None:
        raise ParticipationNotFound(str(event_id))
    updated = replace(current, placement=placement)
    participations.update(updated)
    return updated


def list_event_roster(
    events: EventRepository,
    participations: ParticipationRepository,
    participants: ParticipantRepository,
    *,
    event_id: uuid.UUID,
) -> EventRoster:
    event = _event_or_404(events, event_id)
    rows = participations.list_for_event(event_id)
    people = participants.get_many(p.participant_id for p in rows)
    roster = [
        RosterRow(
            participant_id=p.participant_id,
            pseudo=people[p.participant_id].pseudo,
            fullname=people[p.participant_id].fullname,
            intent=p.intent,
            placement=p.placement,
            invites=p.invites,
            signed_up_at=p.signed_up_at,
        )
        for p in rows
        if p.participant_id in people
    ]
    return EventRoster(event=event, rows=roster, seats_taken=seats_taken(rows))


def participant_history(
    events: EventRepository,
    participations: ParticipationRepository,
    *,
    participant_id: uuid.UUID,
) -> list[HistoryEntry]:
    rows = participations.list_for_participant(participant_id)
    known = events.get_many(p.event_id for p in rows)
    return [
        HistoryEntry(
            event_id=p.event_id,
            title=known[p.event_id].title,
            place=known[p.event_id].place,
            starts_at=known[p.event_id].starts_at,
            intent=p.intent,
            placement=p.placement,
            invites=p.invites,
        )
        for p in rows
        if p.event_id in known
    ]


@dataclass(frozen=True)
class AdminEventRow:
    event: Event
    is_closed: bool


def list_all_events(events: EventRepository, *, now: datetime) -> list[AdminEventRow]:
    """Admin view: every event, closed ones included, each with its closed flag."""
    return [AdminEventRow(event=e, is_closed=is_closed(e, now)) for e in events.list_all()]


def list_open_events(events: EventRepository, *, now: datetime) -> list[Event]:
    """Participant view: events that are not over yet."""
    return [e for e in events.list_all() if not is_closed(e, now)]


def get_open_event(events: EventRepository, *, event_id: uuid.UUID, now: datetime) -> Event:
    return _open_event(events, event_id, now)


def get_own_participation(
    events: EventRepository,
    participations: ParticipationRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
) -> Participation:
    _open_event(events, event_id, now)
    participation = participations.get(event_id, participant_id)
    if participation is None:
        raise ParticipationNotFound(str(event_id))
    return participation
