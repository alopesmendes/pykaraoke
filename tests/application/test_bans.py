import uuid
from datetime import UTC, datetime, timedelta

import pytest

from application.karaoke.services import (
    ban_participant,
    delete_event,
    is_globally_banned,
    sign_in,
    sign_up,
    sign_up_to_event,
    unban_participant,
    update_participation,
)
from domain.karaoke.entities import Event, Intent, Placement
from domain.karaoke.exceptions import (
    AlreadyBanned,
    BannedFromEvent,
    BanNotFound,
    EventStarted,
    InvalidCredentials,
)

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)
DEADLINE = START - timedelta(days=1)
BEFORE_DEADLINE = DEADLINE - timedelta(days=2)
AFTER_DEADLINE = DEADLINE + timedelta(hours=1)
AFTER_START = START + timedelta(hours=1)
PASSWORD = "Karaoke-night-1"


def add_event(events, *, capacity=5, starts_at=START) -> Event:
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=starts_at,
        capacity=capacity,
        signup_deadline=starts_at - timedelta(days=1),
    )
    events.add(event)
    return event


def join(events, participations, bans, event, *, invites=0, now, who=None):
    who = who or uuid.uuid4()
    sign_up_to_event(
        events,
        participations,
        bans,
        event_id=event.id,
        participant_id=who,
        invites=invites,
        now=now,
    )
    return who


# delete an event


def test_delete_before_the_start_removes_the_event_its_participations_and_its_bans(
    events, participations, bans
):
    event = add_event(events)
    who = join(events, participations, bans, event, now=BEFORE_DEADLINE)
    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=uuid.uuid4(),
        event_id=event.id,
        now=BEFORE_DEADLINE,
    )

    delete_event(events, participations, bans, event_id=event.id, now=BEFORE_DEADLINE)

    assert events.get(event.id) is None
    assert participations.get(event.id, who) is None
    assert not bans.is_banned_from(uuid.uuid4(), event.id)


def test_delete_after_the_start_is_refused(events, participations, bans):
    event = add_event(events)

    with pytest.raises(EventStarted):
        delete_event(events, participations, bans, event_id=event.id, now=AFTER_START)
    assert events.get(event.id) is not None


# global ban


class _Issuer:
    def __init__(self):
        self.revoked: list[uuid.UUID] = []

    def issue(self, participant_id):  # pragma: no cover - not used here
        raise NotImplementedError

    def revoke_all(self, participant_id):
        self.revoked.append(participant_id)


def test_global_ban_turns_a_correct_password_into_invalid_credentials(
    participants, hasher, issuer, bans, events, participations
):
    created = sign_up(
        participants, hasher, issuer, fullname="Marie Curie", pseudo="marie", password=PASSWORD
    )
    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=created.participant.id,
        event_id=None,
        now=BEFORE_DEADLINE,
    )

    with pytest.raises(InvalidCredentials):
        sign_in(participants, hasher, issuer, bans, pseudo="marie", password=PASSWORD)


def test_global_ban_revokes_the_refresh_tokens_of_the_banned_person(events, participations, bans):
    who = uuid.uuid4()
    issuer_for_ban = _Issuer()

    ban_participant(
        events,
        participations,
        bans,
        issuer_for_ban,
        participant_id=who,
        event_id=None,
        now=BEFORE_DEADLINE,
    )

    assert issuer_for_ban.revoked == [who]


def test_global_ban_frees_the_seat_and_promotes_the_next_waiting_person(
    events, participations, bans
):
    event = add_event(events, capacity=2)
    first = join(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)
    second = join(events, participations, bans, event, invites=1, now=AFTER_DEADLINE)
    assert participations.get(event.id, second).placement is Placement.WAITING

    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=first,
        event_id=None,
        now=AFTER_DEADLINE,
    )

    assert participations.get(event.id, first).placement is Placement.REFUSED
    assert participations.get(event.id, second).placement is Placement.ACCEPTED


def test_global_ban_removes_the_person_from_every_upcoming_event(events, participations, bans):
    soon = add_event(events, starts_at=START)
    later = add_event(events, starts_at=START + timedelta(days=7))
    who = join(events, participations, bans, soon, now=BEFORE_DEADLINE)
    join(events, participations, bans, later, now=BEFORE_DEADLINE, who=who)

    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=who,
        event_id=None,
        now=BEFORE_DEADLINE,
    )

    for event in (soon, later):
        row = participations.get(event.id, who)
        assert (row.intent, row.placement) == (Intent.NOT_GOING, Placement.REFUSED)


def test_is_globally_banned_reports_only_global_bans(events, participations, bans):
    global_one = uuid.uuid4()
    event_one = uuid.uuid4()
    event = add_event(events)
    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=global_one,
        event_id=None,
        now=BEFORE_DEADLINE,
    )
    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=event_one,
        event_id=event.id,
        now=BEFORE_DEADLINE,
    )

    assert is_globally_banned(bans, global_one) is True
    assert is_globally_banned(bans, event_one) is False


# per-event ban


def test_per_event_ban_blocks_signing_up_to_that_event_only(events, participations, bans):
    banned_from = add_event(events)
    other = add_event(events, starts_at=START + timedelta(days=7))
    who = uuid.uuid4()
    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=who,
        event_id=banned_from.id,
        now=BEFORE_DEADLINE,
    )

    with pytest.raises(BannedFromEvent):
        join(events, participations, bans, banned_from, now=BEFORE_DEADLINE, who=who)
    assert join(events, participations, bans, other, now=BEFORE_DEADLINE, who=who)


def test_per_event_ban_removes_the_seat_in_that_event_only(events, participations, bans):
    banned_from = add_event(events, starts_at=START)
    other = add_event(events, starts_at=START + timedelta(days=7))
    who = join(events, participations, bans, banned_from, now=BEFORE_DEADLINE)
    join(events, participations, bans, other, now=BEFORE_DEADLINE, who=who)

    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=who,
        event_id=banned_from.id,
        now=BEFORE_DEADLINE,
    )

    assert participations.get(banned_from.id, who).placement is Placement.REFUSED
    assert participations.get(other.id, who).placement is Placement.WAITING


def test_a_banned_participant_cannot_change_their_participation_in_that_event(
    events, participations, bans
):
    event = add_event(events)
    who = join(events, participations, bans, event, now=BEFORE_DEADLINE)
    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=who,
        event_id=event.id,
        now=BEFORE_DEADLINE,
    )

    with pytest.raises(BannedFromEvent):
        update_participation(
            events,
            participations,
            bans,
            event_id=event.id,
            participant_id=who,
            invites=1,
            now=BEFORE_DEADLINE,
        )


def test_banning_the_same_scope_twice_is_refused(events, participations, bans):
    who = uuid.uuid4()
    kwargs = {"participant_id": who, "event_id": None, "now": BEFORE_DEADLINE}
    ban_participant(events, participations, bans, _Issuer(), **kwargs)

    with pytest.raises(AlreadyBanned):
        ban_participant(events, participations, bans, _Issuer(), **kwargs)


# unban


def test_unban_restores_sign_up_to_the_event(events, participations, bans):
    event = add_event(events)
    who = uuid.uuid4()
    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=who,
        event_id=event.id,
        now=BEFORE_DEADLINE,
    )
    unban_participant(bans, participant_id=who, event_id=event.id)

    assert join(events, participations, bans, event, now=BEFORE_DEADLINE, who=who)


def test_unban_does_not_restore_the_placement_that_was_lost(events, participations, bans):
    event = add_event(events)
    who = join(events, participations, bans, event, now=BEFORE_DEADLINE)
    ban_participant(
        events,
        participations,
        bans,
        _Issuer(),
        participant_id=who,
        event_id=event.id,
        now=BEFORE_DEADLINE,
    )

    unban_participant(bans, participant_id=who, event_id=event.id)

    assert participations.get(event.id, who).placement is Placement.REFUSED


def test_unban_without_a_ban_is_not_found(bans):
    with pytest.raises(BanNotFound):
        unban_participant(bans, participant_id=uuid.uuid4(), event_id=None)
