import uuid
from dataclasses import replace

import pytest

from application.karaoke.commands.events.ban_participant_command import BanParticipantCommand
from application.karaoke.commands.events.update_participation_command import (
    UpdateParticipationCommand,
)
from application.karaoke.use_cases.events.ban_participant_use_case import BanParticipantUseCase
from application.karaoke.use_cases.events.update_participation_use_case import (
    UpdateParticipationUseCase,
)
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.ban_exceptions import BannedFromEvent
from domain.karaoke.exceptions.event_exceptions import EventClosed
from domain.karaoke.exceptions.participation_exceptions import (
    InvalidInvites,
    InviteOverflow,
    ParticipationNotFound,
)
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, AFTER_START, BEFORE_DEADLINE
from tests.fakes.security.fake_token_issuer import FakeTokenIssuer


def test_participant_changes_intent_and_invites_when_it_fits(
    events, participations, bans, songs, duets
):
    event = add_big_event(events, capacity=5)
    who, _ = join_event(events, participations, bans, event, now=AFTER_DEADLINE)

    updated = UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
        UpdateParticipationCommand(
            event_id=event.id,
            participant_id=who,
            intent=Intent.NOT_GOING,
            invites=2,
            now=AFTER_DEADLINE,
        )
    )

    assert updated.intent is Intent.NOT_GOING
    assert updated.invites == 2
    assert participations.get(event.id, who) == updated


def test_invite_change_over_capacity_is_refused_and_nothing_changes(
    events, participations, bans, songs, duets
):
    event = add_big_event(events, capacity=3)
    who, mine = join_event(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)
    join_event(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)

    with pytest.raises(InviteOverflow):
        UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
            UpdateParticipationCommand(
                event_id=event.id, participant_id=who, invites=2, now=AFTER_DEADLINE
            )
        )
    assert participations.get(event.id, who).invites == 0


def test_invite_change_before_the_deadline_is_not_checked_against_seats(
    events, participations, bans, songs, duets
):
    event = add_big_event(events, capacity=2)
    who, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)

    updated = UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
        UpdateParticipationCommand(
            event_id=event.id, participant_id=who, invites=3, now=BEFORE_DEADLINE
        )
    )

    assert updated.invites == 3


def test_not_going_frees_the_seat_and_promotes_the_next_waiting_person(
    events, participations, bans, songs, duets
):
    event = add_big_event(events, capacity=2)
    first, _ = join_event(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)
    second, _ = join_event(events, participations, bans, event, invites=1, now=AFTER_DEADLINE)
    assert participations.get(event.id, second).placement is Placement.WAITING

    UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
        UpdateParticipationCommand(
            event_id=event.id, participant_id=first, intent=Intent.NOT_GOING, now=AFTER_DEADLINE
        )
    )

    assert participations.get(event.id, second).placement is Placement.ACCEPTED


def test_a_seat_freed_before_the_deadline_is_not_promoted_yet(
    events, participations, bans, songs, duets
):
    event = add_big_event(events, capacity=2)
    holder, _ = join_event(events, participations, bans, event, invites=0, now=BEFORE_DEADLINE)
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
    waiting, _ = join_event(events, participations, bans, event, invites=1, now=BEFORE_DEADLINE)

    UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
        UpdateParticipationCommand(
            event_id=event.id, participant_id=holder, intent=Intent.NOT_GOING, now=BEFORE_DEADLINE
        )
    )

    assert participations.get(event.id, waiting).placement is Placement.WAITING


def test_changing_intent_without_a_signup_is_not_found(events, participations, bans, songs, duets):
    event = add_big_event(events)

    with pytest.raises(ParticipationNotFound):
        UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
            UpdateParticipationCommand(
                event_id=event.id,
                participant_id=uuid.uuid4(),
                intent=Intent.NOT_GOING,
                now=BEFORE_DEADLINE,
            )
        )


def test_changing_a_closed_event_is_refused(events, participations, bans, songs, duets):
    event = add_big_event(events)
    who, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)

    with pytest.raises(EventClosed):
        UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
            UpdateParticipationCommand(
                event_id=event.id, participant_id=who, intent=Intent.NOT_GOING, now=AFTER_START
            )
        )


def test_changing_a_participation_locks_the_event(events, participations, bans, songs, duets):
    event = add_big_event(events, capacity=2)
    who, _ = join_event(events, participations, bans, event, now=AFTER_DEADLINE)
    events.locked.clear()

    UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
        UpdateParticipationCommand(
            event_id=event.id, participant_id=who, invites=1, now=AFTER_DEADLINE
        )
    )

    assert event.id in events.locked


def test_a_banned_participant_cannot_change_their_participation_in_that_event(
    events, participations, bans, songs, duets, participants
):
    event = add_big_event(events)
    who, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    BanParticipantUseCase(
        events, participations, bans, FakeTokenIssuer(), songs, duets, participants
    ).execute(BanParticipantCommand(participant_id=who, event_id=event.id, now=BEFORE_DEADLINE))

    with pytest.raises(BannedFromEvent):
        UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
            UpdateParticipationCommand(
                event_id=event.id, participant_id=who, invites=1, now=BEFORE_DEADLINE
            )
        )


def test_changing_to_four_invites_is_refused_and_nothing_changes(
    events, participations, bans, songs, duets
):
    event = add_big_event(events, capacity=10)
    who, _ = join_event(events, participations, bans, event, invites=1, now=BEFORE_DEADLINE)

    with pytest.raises(InvalidInvites):
        UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
            UpdateParticipationCommand(
                event_id=event.id, participant_id=who, invites=4, now=BEFORE_DEADLINE
            )
        )

    assert participations.get(event.id, who).invites == 1


def test_a_participation_stored_with_more_than_three_invites_keeps_them_on_an_intent_change(
    events, participations, bans, songs, duets
):
    event = add_big_event(events, capacity=10)
    who, mine = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    participations.update(replace(mine, invites=5))

    updated = UpdateParticipationUseCase(events, participations, bans, songs, duets).execute(
        UpdateParticipationCommand(
            event_id=event.id, participant_id=who, intent=Intent.NOT_GOING, now=BEFORE_DEADLINE
        )
    )

    assert updated.invites == 5
