import uuid
from datetime import UTC, datetime, timedelta

import pytest

from application.karaoke.services import (
    create_event,
    get_open_event,
    get_own_participation,
    list_all_events,
    list_event_roster,
    list_open_events,
    override_placement,
    participant_history,
    place_due_events,
    place_event,
    sign_up_to_event,
    update_participation,
)
from domain.karaoke.entities import Event, Intent, Participant, Participation, Placement
from domain.karaoke.exceptions import (
    AlreadySignedUp,
    EventClosed,
    EventNotFound,
    InvalidEvent,
    InvalidInvites,
    InviteOverflow,
    ParticipationNotFound,
)

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)
DEADLINE = START - timedelta(days=1)
BEFORE_DEADLINE = DEADLINE - timedelta(days=2)
AFTER_DEADLINE = DEADLINE + timedelta(hours=1)
AFTER_START = START + timedelta(hours=1)


def add_event(events, *, capacity=5, starts_at=START, deadline=None) -> Event:
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=starts_at,
        capacity=capacity,
        signup_deadline=deadline or starts_at - timedelta(days=1),
    )
    events.add(event)
    return event


def sign_up(events, participations, bans, event, *, invites=0, now, who=None):
    who = who or uuid.uuid4()
    p = sign_up_to_event(
        events,
        participations,
        bans,
        event_id=event.id,
        participant_id=who,
        invites=invites,
        now=now,
    )
    return who, p


def seed_previous(participations, events, *, placement, starts_at=START - timedelta(days=7)):
    """Put a participant's participation in an earlier event, with the given placement."""
    previous = add_event(events, starts_at=starts_at)
    who = uuid.uuid4()
    participations.add(
        Participation(
            id=uuid.uuid4(),
            event_id=previous.id,
            participant_id=who,
            intent=Intent.GOING,
            placement=placement,
            invites=0,
            signed_up_at=starts_at - timedelta(days=1),
        )
    )
    return who


# admin: create an event


def test_create_event_defaults_the_deadline_to_the_day_before(events, bans):
    event = create_event(events, title="Karaoke", place="Chez Marie", starts_at=START, capacity=5)

    assert event.signup_deadline == START - timedelta(days=1)
    assert events.get(event.id) == event


def test_create_event_keeps_an_explicit_deadline(events, bans):
    event = create_event(
        events,
        title="Karaoke",
        place="Chez Marie",
        starts_at=START,
        capacity=5,
        signup_deadline=START - timedelta(hours=6),
    )

    assert event.signup_deadline == START - timedelta(hours=6)


def test_create_event_refuses_a_deadline_after_the_start(events, bans):
    with pytest.raises(InvalidEvent):
        create_event(
            events,
            title="Karaoke",
            place="Chez Marie",
            starts_at=START,
            capacity=5,
            signup_deadline=START + timedelta(hours=1),
        )
    assert events.list_all() == []


def test_create_event_refuses_a_capacity_below_one(events, bans):
    with pytest.raises(InvalidEvent):
        create_event(events, title="Karaoke", place="Chez Marie", starts_at=START, capacity=0)


# participant: sign up


def test_sign_up_before_the_deadline_stays_waiting_until_placed(events, participations, bans):
    event = add_event(events, capacity=5)

    _, p = sign_up(events, participations, bans, event, invites=2, now=BEFORE_DEADLINE)

    assert p.placement is Placement.WAITING
    assert p.intent is Intent.GOING
    assert p.invites == 2


def test_sign_up_after_the_deadline_takes_a_place_when_it_fits(events, participations, bans):
    event = add_event(events, capacity=5)

    _, p = sign_up(events, participations, bans, event, invites=2, now=AFTER_DEADLINE)

    assert p.placement is Placement.ACCEPTED


def test_sign_up_after_the_deadline_waits_when_it_does_not_fit(events, participations, bans):
    event = add_event(events, capacity=2)

    _, p = sign_up(events, participations, bans, event, invites=2, now=AFTER_DEADLINE)

    assert p.placement is Placement.WAITING


def test_signing_up_twice_to_the_same_event_is_refused(events, participations, bans):
    event = add_event(events)
    who, _ = sign_up(events, participations, bans, event, now=BEFORE_DEADLINE)

    with pytest.raises(AlreadySignedUp):
        sign_up_to_event(
            events,
            participations,
            bans,
            event_id=event.id,
            participant_id=who,
            invites=0,
            now=BEFORE_DEADLINE,
        )


def test_sign_up_to_a_closed_event_is_refused(events, participations, bans):
    event = add_event(events)

    with pytest.raises(EventClosed):
        sign_up(events, participations, bans, event, now=AFTER_START)


def test_sign_up_to_an_unknown_event_is_not_found(events, participations, bans):
    with pytest.raises(EventNotFound):
        sign_up_to_event(
            events,
            participations,
            bans,
            event_id=uuid.uuid4(),
            participant_id=uuid.uuid4(),
            invites=0,
            now=BEFORE_DEADLINE,
        )


def test_negative_invites_are_refused_at_sign_up(events, participations, bans):
    event = add_event(events)

    with pytest.raises(InvalidInvites):
        sign_up(events, participations, bans, event, invites=-1, now=BEFORE_DEADLINE)


# admin: placement at the deadline


def test_tier_a_is_placed_before_tier_b_even_if_they_signed_up_later(events, participations, bans):
    event = add_event(events, capacity=2)
    tier_b = seed_previous(participations, events, placement=Placement.ACCEPTED)
    tier_a = uuid.uuid4()
    sign_up(events, participations, bans, event, invites=0, now=BEFORE_DEADLINE, who=tier_b)
    sign_up(
        events,
        participations,
        bans,
        event,
        invites=1,
        now=BEFORE_DEADLINE + timedelta(hours=1),
        who=tier_a,
    )

    place_event(events, participations, event_id=event.id)

    assert participations.get(event.id, tier_a).placement is Placement.ACCEPTED
    assert participations.get(event.id, tier_b).placement is Placement.WAITING


def test_within_a_tier_the_first_sign_up_gets_the_place(events, participations, bans):
    event = add_event(events, capacity=1)
    first, _ = sign_up(events, participations, bans, event, now=BEFORE_DEADLINE)
    second, _ = sign_up(
        events, participations, bans, event, now=BEFORE_DEADLINE + timedelta(hours=1)
    )

    place_event(events, participations, event_id=event.id)

    assert participations.get(event.id, first).placement is Placement.ACCEPTED
    assert participations.get(event.id, second).placement is Placement.WAITING


def test_placement_never_goes_over_capacity(events, participations, bans):
    event = add_event(events, capacity=3)
    sign_up(events, participations, bans, event, invites=2, now=BEFORE_DEADLINE)
    sign_up(
        events, participations, bans, event, invites=0, now=BEFORE_DEADLINE + timedelta(hours=1)
    )

    place_event(events, participations, event_id=event.id)

    accepted = [
        p for p in participations.list_for_event(event.id) if p.placement is Placement.ACCEPTED
    ]
    assert sum(1 + p.invites for p in accepted) <= 3


def test_placement_leaves_out_people_who_are_not_going(events, participations, bans):
    event = add_event(events, capacity=5)
    who, _ = sign_up(events, participations, bans, event, now=BEFORE_DEADLINE)
    update_participation(
        events,
        participations,
        bans,
        event_id=event.id,
        participant_id=who,
        intent=Intent.NOT_GOING,
        now=BEFORE_DEADLINE,
    )

    place_event(events, participations, event_id=event.id)

    assert participations.get(event.id, who).placement is Placement.WAITING


def test_place_due_events_only_places_events_whose_deadline_has_passed(
    events, participations, bans
):
    due = add_event(events, capacity=5)
    not_due = add_event(events, capacity=5, starts_at=START + timedelta(days=30))
    due_who, _ = sign_up(events, participations, bans, due, now=BEFORE_DEADLINE)
    not_due_who, _ = sign_up(events, participations, bans, not_due, now=BEFORE_DEADLINE)

    place_due_events(events, participations, now=AFTER_DEADLINE)

    assert participations.get(due.id, due_who).placement is Placement.ACCEPTED
    assert participations.get(not_due.id, not_due_who).placement is Placement.WAITING


# participant: change intent and invites


def test_participant_changes_intent_and_invites_when_it_fits(events, participations, bans):
    event = add_event(events, capacity=5)
    who, _ = sign_up(events, participations, bans, event, now=AFTER_DEADLINE)

    updated = update_participation(
        events,
        participations,
        bans,
        event_id=event.id,
        participant_id=who,
        intent=Intent.NOT_GOING,
        invites=2,
        now=AFTER_DEADLINE,
    )

    assert updated.intent is Intent.NOT_GOING
    assert updated.invites == 2
    assert participations.get(event.id, who) == updated


def test_invite_change_over_capacity_is_refused_and_nothing_changes(events, participations, bans):
    event = add_event(events, capacity=3)
    who, mine = sign_up(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)
    sign_up(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)

    with pytest.raises(InviteOverflow):
        update_participation(
            events,
            participations,
            bans,
            event_id=event.id,
            participant_id=who,
            invites=2,
            now=AFTER_DEADLINE,
        )
    assert participations.get(event.id, who).invites == 0


def test_invite_change_before_the_deadline_is_not_checked_against_seats(
    events, participations, bans
):
    event = add_event(events, capacity=2)
    who, _ = sign_up(events, participations, bans, event, now=BEFORE_DEADLINE)

    updated = update_participation(
        events,
        participations,
        bans,
        event_id=event.id,
        participant_id=who,
        invites=10,
        now=BEFORE_DEADLINE,
    )

    assert updated.invites == 10


def test_not_going_frees_the_seat_and_promotes_the_next_waiting_person(
    events, participations, bans
):
    event = add_event(events, capacity=2)
    first, _ = sign_up(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)
    second, _ = sign_up(events, participations, bans, event, invites=1, now=AFTER_DEADLINE)
    assert participations.get(event.id, second).placement is Placement.WAITING

    update_participation(
        events,
        participations,
        bans,
        event_id=event.id,
        participant_id=first,
        intent=Intent.NOT_GOING,
        now=AFTER_DEADLINE,
    )

    assert participations.get(event.id, second).placement is Placement.ACCEPTED


def test_a_seat_freed_before_the_deadline_is_not_promoted_yet(events, participations, bans):
    event = add_event(events, capacity=2)
    holder, _ = sign_up(events, participations, bans, event, invites=0, now=BEFORE_DEADLINE)
    participations.update(
        Participation(
            id=participations.get(event.id, holder).id,
            event_id=event.id,
            participant_id=holder,
            intent=Intent.GOING,
            placement=Placement.ACCEPTED,
            invites=0,
            signed_up_at=BEFORE_DEADLINE,
        )
    )
    waiting, _ = sign_up(events, participations, bans, event, invites=1, now=BEFORE_DEADLINE)

    update_participation(
        events,
        participations,
        bans,
        event_id=event.id,
        participant_id=holder,
        intent=Intent.NOT_GOING,
        now=BEFORE_DEADLINE,
    )

    assert participations.get(event.id, waiting).placement is Placement.WAITING


def test_changing_intent_without_a_signup_is_not_found(events, participations, bans):
    event = add_event(events)

    with pytest.raises(ParticipationNotFound):
        update_participation(
            events,
            participations,
            bans,
            event_id=event.id,
            participant_id=uuid.uuid4(),
            intent=Intent.NOT_GOING,
            now=BEFORE_DEADLINE,
        )


def test_changing_a_closed_event_is_refused(events, participations, bans):
    event = add_event(events)
    who, _ = sign_up(events, participations, bans, event, now=BEFORE_DEADLINE)

    with pytest.raises(EventClosed):
        update_participation(
            events,
            participations,
            bans,
            event_id=event.id,
            participant_id=who,
            intent=Intent.NOT_GOING,
            now=AFTER_START,
        )


# admin: override and roster


def test_admin_override_can_accept_beyond_capacity(events, participations, bans):
    event = add_event(events, capacity=1)
    sign_up(events, participations, bans, event, invites=3, now=AFTER_DEADLINE)
    late, _ = sign_up(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)

    override_placement(
        events,
        participations,
        event_id=event.id,
        participant_id=late,
        placement=Placement.ACCEPTED,
    )

    assert participations.get(event.id, late).placement is Placement.ACCEPTED


def test_admin_can_refuse_a_participant(events, participations, bans):
    event = add_event(events)
    who, _ = sign_up(events, participations, bans, event, now=AFTER_DEADLINE)

    refused = override_placement(
        events,
        participations,
        event_id=event.id,
        participant_id=who,
        placement=Placement.REFUSED,
    )

    assert refused.placement is Placement.REFUSED


def test_roster_lists_each_participant_with_invites_and_headcount(
    events, participations, bans, participants
):
    event = add_event(events, capacity=5)
    marie = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=START)
    participants.participants["marie"] = marie
    sign_up(events, participations, bans, event, invites=2, now=AFTER_DEADLINE, who=marie.id)

    roster = list_event_roster(events, participations, participants, event_id=event.id)

    assert roster.capacity == 5
    assert roster.seats_taken == 3
    assert [(r.pseudo, r.fullname, r.invites) for r in roster.rows] == [("marie", "Marie Curie", 2)]


def test_roster_of_a_closed_event_is_still_available_to_the_admin(
    events, participations, bans, participants
):
    event = add_event(events)
    someone = Participant(id=uuid.uuid4(), fullname="Ana", pseudo="ana", created_at=START)
    participants.participants["ana"] = someone
    sign_up(events, participations, bans, event, now=BEFORE_DEADLINE, who=someone.id)

    roster = list_event_roster(events, participations, participants, event_id=event.id)

    assert len(roster.rows) == 1


def test_history_lists_each_event_the_participant_signed_up_to(events, participations, bans):
    earlier = add_event(events, starts_at=START - timedelta(days=7))
    later = add_event(events, starts_at=START)
    who, _ = sign_up(
        events, participations, bans, earlier, invites=1, now=BEFORE_DEADLINE - timedelta(days=7)
    )
    sign_up(events, participations, bans, later, invites=0, now=BEFORE_DEADLINE, who=who)

    history = participant_history(events, participations, participant_id=who)

    assert [(h.event_id, h.invites) for h in history] == [(earlier.id, 1), (later.id, 0)]


# participant: what they may see


def test_open_events_hide_events_that_are_over(events, bans):
    upcoming = add_event(events, starts_at=START)
    add_event(events, starts_at=START - timedelta(days=30))

    assert [e.id for e in list_open_events(events, now=BEFORE_DEADLINE)] == [upcoming.id]


def test_admin_list_keeps_closed_events_and_flags_them(events, participations, bans):
    upcoming = add_event(events, starts_at=START)
    past = add_event(events, starts_at=START - timedelta(days=30))

    rows = list_all_events(events, participations, now=BEFORE_DEADLINE)

    assert [(r.event.id, r.is_closed) for r in rows] == [(past.id, True), (upcoming.id, False)]


def test_admin_list_counts_the_seats_each_event_has_taken(events, participations, bans):
    event = add_event(events, capacity=5, starts_at=START)
    other = add_event(events, capacity=5, starts_at=START)
    sign_up(events, participations, bans, event, now=AFTER_DEADLINE, invites=2)
    sign_up(events, participations, bans, other, now=BEFORE_DEADLINE)

    rows = {
        r.event.id: r.seats_taken
        for r in list_all_events(events, participations, now=BEFORE_DEADLINE)
    }

    assert rows == {event.id: 3, other.id: 0}


def test_signing_up_locks_the_event_before_counting_seats(events, participations, bans):
    event = add_event(events, capacity=2)

    sign_up(events, participations, bans, event, now=AFTER_DEADLINE)

    assert events.locked == [event.id]


def test_changing_a_participation_locks_the_event(events, participations, bans):
    event = add_event(events, capacity=2)
    who, _ = sign_up(events, participations, bans, event, now=AFTER_DEADLINE)
    events.locked.clear()

    update_participation(
        events,
        participations,
        bans,
        event_id=event.id,
        participant_id=who,
        invites=1,
        now=AFTER_DEADLINE,
    )

    assert event.id in events.locked


def test_a_closed_event_cannot_be_opened_by_a_participant(events, bans):
    event = add_event(events)

    with pytest.raises(EventClosed):
        get_open_event(events, event_id=event.id, now=AFTER_START)


def test_own_placement_is_visible_while_the_event_is_open(events, participations, bans):
    event = add_event(events)
    who, p = sign_up(events, participations, bans, event, now=AFTER_DEADLINE)

    own = get_own_participation(
        events, participations, event_id=event.id, participant_id=who, now=AFTER_DEADLINE
    )

    assert own == p


def test_own_placement_on_a_closed_event_is_refused(events, participations, bans):
    event = add_event(events)
    who, _ = sign_up(events, participations, bans, event, now=BEFORE_DEADLINE)

    with pytest.raises(EventClosed):
        get_own_participation(
            events, participations, event_id=event.id, participant_id=who, now=AFTER_START
        )
