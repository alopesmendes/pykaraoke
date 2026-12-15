import logging
import uuid
from dataclasses import dataclass, replace
from datetime import UTC, datetime

from application.karaoke.interfaces import (
    BanRepository,
    DuetRequestRepository,
    EventRepository,
    ParticipantRepository,
    ParticipationRepository,
    PasswordHasher,
    SongMetadata,
    SongMetadataGateway,
    SongRepository,
    TokenIssuer,
    TokenPair,
)
from domain.karaoke.entities import (
    DEFAULT_DURATION_MINUTES,
    Ban,
    DuetRequest,
    DuetStatus,
    Event,
    Intent,
    Participant,
    Participation,
    Placement,
    Song,
    SongProvider,
    check_password_length,
    check_password_strength,
)
from domain.karaoke.exceptions import (
    AlreadySignedUp,
    BannedFromEvent,
    BanNotFound,
    CannotDuetOwnSong,
    DuetAlreadyRequested,
    DuetRequestNotFound,
    DurationRequired,
    EventClosed,
    EventNotFound,
    EventStarted,
    InvalidCredentials,
    InvalidDuetAnswer,
    InvalidInvites,
    NotASinger,
    NotSongOwner,
    ParticipantNotFound,
    ParticipationNotFound,
    SongAlreadyAdded,
    SongLookupFailed,
    SongNotFound,
)
from domain.karaoke.playlist import (
    approx_songs,
    check_manual_duration,
    check_share_open,
    parse_song_url,
    singer_count,
    time_share_seconds,
    used_seconds,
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
    duration_minutes: int = DEFAULT_DURATION_MINUTES,
) -> Event:
    deadline = default_signup_deadline(starts_at) if signup_deadline is None else signup_deadline
    check_event_schedule(
        capacity=capacity,
        starts_at=starts_at,
        signup_deadline=deadline,
        duration_minutes=duration_minutes,
    )
    event = Event(
        id=uuid.uuid4(),
        title=title,
        place=place,
        starts_at=starts_at,
        capacity=capacity,
        signup_deadline=deadline,
        duration_minutes=duration_minutes,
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
    seats_taken: int


def list_all_events(
    events: EventRepository,
    participations: ParticipationRepository,
    *,
    now: datetime,
) -> list[AdminEventRow]:
    """Admin view: every event, closed ones included, each with its closed flag and seats taken.

    Two queries whatever the number of events: one for the events, one for every participation.
    """
    by_event: dict[uuid.UUID, list[Participation]] = {}
    for participation in participations.list_all():
        by_event.setdefault(participation.event_id, []).append(participation)
    return [
        AdminEventRow(
            event=e,
            is_closed=is_closed(e, now),
            seats_taken=seats_taken(by_event.get(e.id, [])),
        )
        for e in events.list_all()
    ]


@dataclass(frozen=True)
class Profile:
    pseudo: str
    fullname: str
    is_staff: bool


def get_profile(
    participants: ParticipantRepository, *, participant_id: uuid.UUID, is_staff: bool
) -> Profile:
    """Who the caller is. `is_staff` comes from the signed-in user, not from the database."""
    person = participants.get_many([participant_id]).get(participant_id)
    if person is None:
        raise ParticipantNotFound(str(participant_id))
    return Profile(pseudo=person.pseudo, fullname=person.fullname, is_staff=is_staff)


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


# ---------------------------------------------------------------------------
# Playlist, time budget and duets
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PlaylistItem:
    song: Song
    owner_pseudo: str
    co_singers: list[str]
    is_mine: bool


@dataclass(frozen=True)
class PlaylistPage:
    count: int
    page: int
    page_size: int
    items: list[PlaylistItem]


@dataclass(frozen=True)
class Budget:
    event_seconds: int
    singers: int
    share_seconds: int
    approx_songs: int
    used_seconds: int
    remaining_share_seconds: int
    event_remaining_seconds: int


def _singers(event: Event, participations: ParticipationRepository, now: datetime) -> int:
    rows = participations.list_for_event(event.id)
    accepted_going = sum(
        1 for p in rows if p.placement is Placement.ACCEPTED and p.intent is Intent.GOING
    )
    return singer_count(event, accepted_going=accepted_going, now=now)


def _share(event: Event, participations: ParticipationRepository, now: datetime) -> int:
    return time_share_seconds(event, _singers(event, participations, now))


def _reader_row(
    events: EventRepository,
    participations: ParticipationRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
) -> Event:
    """Only going participants read the playlist and the budget. Anyone else gets 404."""
    event = _open_event(events, event_id, now)
    row = participations.get(event_id, participant_id)
    if row is None or row.intent is not Intent.GOING:
        raise ParticipationNotFound(str(event_id))
    return event


def _singer_row(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
) -> Event:
    """Only accepted, going participants add songs or ask for duets."""
    event = _open_event(events, event_id, now)
    if bans.is_banned_from(participant_id, event_id):
        raise BannedFromEvent(str(event_id))
    row = participations.get(event_id, participant_id)
    if row is None:
        raise ParticipationNotFound(str(event_id))
    if row.intent is not Intent.GOING or row.placement is not Placement.ACCEPTED:
        raise NotASinger(str(event_id))
    return event


def _song_in_event(songs: SongRepository, event_id: uuid.UUID, song_id: uuid.UUID) -> Song:
    song = songs.get(song_id)
    if song is None or song.event_id != event_id:
        raise SongNotFound(str(song_id))
    return song


def _own_song(
    songs: SongRepository, event_id: uuid.UUID, song_id: uuid.UUID, owner_id: uuid.UUID
) -> Song:
    song = _song_in_event(songs, event_id, song_id)
    if song.owner_id != owner_id:
        raise NotSongOwner(str(song_id))
    return song


def _lookup(
    metadata: SongMetadataGateway, provider: SongProvider, external_id: str
) -> SongMetadata:
    try:
        return metadata.fetch(provider, external_id)
    except SongLookupFailed as exc:
        raise DurationRequired(external_id) from exc


def _details(
    metadata: SongMetadataGateway,
    provider: SongProvider,
    external_id: str,
    *,
    duration_seconds: int | None,
    title: str | None,
) -> SongMetadata:
    """The lookup first. A length typed by the singer is used only when the lookup fails."""
    try:
        return metadata.fetch(provider, external_id)
    except SongLookupFailed as exc:
        if duration_seconds is None:
            raise DurationRequired(external_id) from exc
    check_manual_duration(duration_seconds)
    return SongMetadata(
        title=(title or "").strip() or external_id, duration_seconds=duration_seconds
    )


def _check_add(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    songs: SongRepository,
    *,
    event_id: uuid.UUID,
    owner_id: uuid.UUID,
    url: str,
    now: datetime,
) -> tuple[SongProvider, str]:
    """Every refusal for a new song, without a lookup. Run before it, and again under the lock."""
    event = _singer_row(
        events, participations, bans, event_id=event_id, participant_id=owner_id, now=now
    )
    provider, external_id = parse_song_url(url)
    existing = songs.find_by_external(event_id, provider, external_id)
    if existing is not None:
        raise SongAlreadyAdded(existing.id)
    used = used_seconds(songs.list_for_owner(event_id, owner_id), owner_id)
    check_share_open(used=used, share=_share(event, participations, now))
    return provider, external_id


def add_song(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    songs: SongRepository,
    metadata: SongMetadataGateway,
    *,
    event_id: uuid.UUID,
    owner_id: uuid.UUID,
    url: str,
    now: datetime,
    duration_seconds: int | None = None,
    title: str | None = None,
) -> Song:
    """Add a song. The length lookup is a network call, so it runs with no lock held.

    The checks run again under the lock before the save, so two requests at once cannot both
    add the same song.
    """
    check = {
        "event_id": event_id,
        "owner_id": owner_id,
        "url": url,
        "now": now,
    }
    provider, external_id = _check_add(events, participations, bans, songs, **check)
    details = _details(
        metadata, provider, external_id, duration_seconds=duration_seconds, title=title
    )
    events.lock(event_id)
    _check_add(events, participations, bans, songs, **check)
    song = Song(
        id=uuid.uuid4(),
        event_id=event_id,
        owner_id=owner_id,
        provider=provider,
        external_id=external_id,
        url=url.strip(),
        title=details.title,
        duration_seconds=details.duration_seconds,
        added_at=now,
    )
    songs.add(song)
    return song


def _check_edit(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    songs: SongRepository,
    *,
    event_id: uuid.UUID,
    song_id: uuid.UUID,
    owner_id: uuid.UUID,
    now: datetime,
    url: str | None,
) -> tuple[Song, SongProvider, str, str]:
    """Every refusal for an edit, with no lookup. Returns the song and its link after the edit."""
    event = _singer_row(
        events, participations, bans, event_id=event_id, participant_id=owner_id, now=now
    )
    song = _own_song(songs, event_id, song_id, owner_id)
    provider, external_id, new_url = song.provider, song.external_id, song.url
    if url is not None:
        provider, external_id = parse_song_url(url)
        clash = songs.find_by_external(event_id, provider, external_id)
        if clash is not None and clash.id != song.id:
            raise SongAlreadyAdded(clash.id)
        new_url = url.strip()
    others = [s for s in songs.list_for_owner(event_id, owner_id) if s.id != song.id]
    check_share_open(used=used_seconds(others, owner_id), share=_share(event, participations, now))
    return song, provider, external_id, new_url


def update_song(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    songs: SongRepository,
    metadata: SongMetadataGateway,
    *,
    event_id: uuid.UUID,
    song_id: uuid.UUID,
    owner_id: uuid.UUID,
    now: datetime,
    url: str | None = None,
    duration_seconds: int | None = None,
    title: str | None = None,
) -> Song:
    """Change the link, the length or the title. A length given here corrects the stored one.

    The lookup runs with no lock held. The checks run again under the lock before the save.
    """
    check = {
        "event_id": event_id,
        "song_id": song_id,
        "owner_id": owner_id,
        "now": now,
        "url": url,
    }
    song, provider, external_id, _ = _check_edit(events, participations, bans, songs, **check)
    new_duration, new_title = song.duration_seconds, song.title
    if duration_seconds is not None:
        check_manual_duration(duration_seconds)
        new_duration = duration_seconds
    elif url is not None:
        found = _lookup(metadata, provider, external_id)
        new_duration, new_title = found.duration_seconds, found.title
    if title is not None:
        new_title = title.strip() or new_title

    events.lock(event_id)
    song, provider, external_id, new_url = _check_edit(events, participations, bans, songs, **check)
    updated = replace(
        song,
        provider=provider,
        external_id=external_id,
        url=new_url,
        title=new_title,
        duration_seconds=new_duration,
    )
    songs.update(updated)
    return updated


def delete_song(
    events: EventRepository,
    songs: SongRepository,
    duets: DuetRequestRepository,
    *,
    event_id: uuid.UUID,
    song_id: uuid.UUID,
    owner_id: uuid.UUID,
    now: datetime,
) -> None:
    _open_event(events, event_id, now)
    song = _own_song(songs, event_id, song_id, owner_id)
    duets.delete_for_songs([song.id])
    songs.delete(song.id)


def list_playlist(
    events: EventRepository,
    participations: ParticipationRepository,
    songs: SongRepository,
    duets: DuetRequestRepository,
    participants: ParticipantRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
    page: int = 1,
    page_size: int = 20,
) -> PlaylistPage:
    """One page of the playlist. A fixed number of queries, whatever the page size."""
    _reader_row(events, participations, event_id=event_id, participant_id=participant_id, now=now)
    count = songs.count(event_id)
    rows = songs.list_page(event_id, limit=page_size, offset=(page - 1) * page_size)
    accepted = [
        d for d in duets.list_for_songs(s.id for s in rows) if d.status is DuetStatus.ACCEPTED
    ]
    people = participants.get_many([s.owner_id for s in rows] + [d.requester_id for d in accepted])
    co_singers: dict[uuid.UUID, list[str]] = {}
    for duet in accepted:
        if duet.requester_id in people:
            co_singers.setdefault(duet.song_id, []).append(people[duet.requester_id].pseudo)
    items = [
        PlaylistItem(
            song=song,
            owner_pseudo=people[song.owner_id].pseudo if song.owner_id in people else "",
            co_singers=co_singers.get(song.id, []),
            is_mine=song.owner_id == participant_id,
        )
        for song in rows
    ]
    return PlaylistPage(count=count, page=page, page_size=page_size, items=items)


def get_budget(
    events: EventRepository,
    participations: ParticipationRepository,
    songs: SongRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
) -> Budget:
    event = _reader_row(
        events, participations, event_id=event_id, participant_id=participant_id, now=now
    )
    everything = songs.list_for_event(event_id)
    singers = _singers(event, participations, now)
    share = time_share_seconds(event, singers)
    mine = used_seconds(everything, participant_id)
    event_seconds = event.duration_minutes * 60
    return Budget(
        event_seconds=event_seconds,
        singers=singers,
        share_seconds=share,
        approx_songs=approx_songs(share),
        used_seconds=mine,
        remaining_share_seconds=max(share - mine, 0),
        event_remaining_seconds=max(event_seconds - sum(s.duration_seconds for s in everything), 0),
    )


def request_duet(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    songs: SongRepository,
    duets: DuetRequestRepository,
    *,
    event_id: uuid.UUID,
    song_id: uuid.UUID,
    requester_id: uuid.UUID,
    now: datetime,
) -> DuetRequest:
    """Ask the owner to sing the song together. The requester's own time is not checked."""
    _singer_row(
        events, participations, bans, event_id=event_id, participant_id=requester_id, now=now
    )
    song = _song_in_event(songs, event_id, song_id)
    if song.owner_id == requester_id:
        raise CannotDuetOwnSong(str(song_id))
    if any(d.requester_id == requester_id for d in duets.list_for_songs([song.id])):
        raise DuetAlreadyRequested(str(song_id))
    request = DuetRequest(
        id=uuid.uuid4(),
        song_id=song.id,
        requester_id=requester_id,
        status=DuetStatus.PENDING,
        created_at=now,
    )
    duets.add(request)
    return request


@dataclass(frozen=True)
class DuetInboxItem:
    request: DuetRequest
    song_title: str
    requester_pseudo: str


def list_duet_inbox(
    events: EventRepository,
    songs: SongRepository,
    duets: DuetRequestRepository,
    participants: ParticipantRepository,
    *,
    event_id: uuid.UUID,
    owner_id: uuid.UUID,
    now: datetime,
) -> list[DuetInboxItem]:
    """Pending duet requests on the caller's songs. A caller with no song here is refused."""
    _open_event(events, event_id, now)
    mine = songs.list_for_owner(event_id, owner_id)
    if not mine:
        raise NotSongOwner(str(event_id))
    titles = {song.id: song.title for song in mine}
    pending = [d for d in duets.list_for_songs(titles) if d.status is DuetStatus.PENDING]
    people = participants.get_many(d.requester_id for d in pending)
    return [
        DuetInboxItem(
            request=d,
            song_title=titles[d.song_id],
            requester_pseudo=people[d.requester_id].pseudo,
        )
        for d in pending
        if d.requester_id in people
    ]


def answer_duet(
    events: EventRepository,
    songs: SongRepository,
    duets: DuetRequestRepository,
    *,
    event_id: uuid.UUID,
    request_id: uuid.UUID,
    owner_id: uuid.UUID,
    status: DuetStatus,
    now: datetime,
) -> DuetRequest:
    _open_event(events, event_id, now)
    if status is DuetStatus.PENDING:
        raise InvalidDuetAnswer("a duet is accepted or declined")
    request = duets.get(request_id)
    if request is None:
        raise DuetRequestNotFound(str(request_id))
    song = songs.get(request.song_id)
    if song is None or song.event_id != event_id:
        raise DuetRequestNotFound(str(request_id))
    if song.owner_id != owner_id:
        raise NotSongOwner(str(song.id))
    updated = replace(request, status=status)
    duets.update(updated)
    return updated


def withdraw_songs(
    events: EventRepository,
    songs: SongRepository,
    duets: DuetRequestRepository,
    *,
    participant_id: uuid.UUID,
    now: datetime,
    event_id: uuid.UUID | None = None,
) -> None:
    """Remove a person's songs, and the duet requests they made, in open events.

    Closed events keep their history. A ban calls this directly. Stopping going or being refused
    goes through `withdraw_if_not_singing`.
    """
    open_events = [
        e
        for e in events.list_all()
        if not is_closed(e, now) and (event_id is None or e.id == event_id)
    ]
    open_song_ids = {s.id for e in open_events for s in songs.list_for_event(e.id)}
    own = [s for s in songs.list_for_participant(participant_id) if s.id in open_song_ids]
    duets.delete_for_songs([s.id for s in own])
    duets.delete_by_requester(participant_id, open_song_ids)
    for song in own:
        songs.delete(song.id)


def withdraw_if_not_singing(
    events: EventRepository,
    participations: ParticipationRepository,
    songs: SongRepository,
    duets: DuetRequestRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
) -> None:
    """After any change of place: a person who is not going, or was refused, loses their songs."""
    row = participations.get(event_id, participant_id)
    if row is None:
        return
    if row.intent is Intent.NOT_GOING or row.placement is Placement.REFUSED:
        withdraw_songs(
            events, songs, duets, participant_id=participant_id, now=now, event_id=event_id
        )


def remove_playlist(
    songs: SongRepository,
    duets: DuetRequestRepository,
    *,
    event_id: uuid.UUID,
) -> None:
    """Remove every song and duet request of an event. Used when the event is deleted."""
    everything = songs.list_for_event(event_id)
    duets.delete_for_songs([s.id for s in everything])
    songs.delete_for_event(event_id)
