import uuid
from datetime import timedelta

import pytest

from application.karaoke.commands.events.ban_participant_command import BanParticipantCommand
from application.karaoke.commands.events.sign_up_to_event_command import SignUpToEventCommand
from application.karaoke.commands.events.unban_participant_command import UnbanParticipantCommand
from application.karaoke.use_cases.events.ban_participant_use_case import BanParticipantUseCase
from application.karaoke.use_cases.events.sign_up_to_event_use_case import SignUpToEventUseCase
from application.karaoke.use_cases.events.unban_participant_use_case import UnbanParticipantUseCase
from domain.karaoke.exceptions.ban_exceptions import BannedFromEvent
from domain.karaoke.exceptions.participation_exceptions import AlreadySignedUp, InvalidInvites
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, BEFORE_DEADLINE, START
from tests.fakes.security.fake_token_issuer import FakeTokenIssuer


def test_signing_up_twice_to_the_same_event_is_refused(events, participations, bans):
    event = add_big_event(events)
    who, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)

    with pytest.raises(AlreadySignedUp):
        SignUpToEventUseCase(events, participations, bans).execute(
            SignUpToEventCommand(
                event_id=event.id, participant_id=who, invites=0, now=BEFORE_DEADLINE
            )
        )


def test_negative_invites_are_refused_at_sign_up(events, participations, bans):
    event = add_big_event(events)

    with pytest.raises(InvalidInvites):
        join_event(events, participations, bans, event, invites=-1, now=BEFORE_DEADLINE)


def test_signing_up_locks_the_event_before_counting_seats(events, participations, bans):
    event = add_big_event(events, capacity=2)

    join_event(events, participations, bans, event, now=AFTER_DEADLINE)

    assert events.locked == [event.id]


def test_per_event_ban_blocks_signing_up_to_that_event_only(
    events, participations, bans, songs, duets, participants
):
    banned_from = add_big_event(events)
    other = add_big_event(events, starts_at=START + timedelta(days=7))
    who = uuid.uuid4()
    BanParticipantUseCase(
        events, participations, bans, FakeTokenIssuer(), songs, duets, participants
    ).execute(
        BanParticipantCommand(participant_id=who, event_id=banned_from.id, now=BEFORE_DEADLINE)
    )

    with pytest.raises(BannedFromEvent):
        join_event(events, participations, bans, banned_from, now=BEFORE_DEADLINE, who=who)
    assert join_event(events, participations, bans, other, now=BEFORE_DEADLINE, who=who)


def test_unban_restores_sign_up_to_the_event(
    events, participations, bans, songs, duets, participants
):
    event = add_big_event(events)
    who = uuid.uuid4()
    BanParticipantUseCase(
        events, participations, bans, FakeTokenIssuer(), songs, duets, participants
    ).execute(BanParticipantCommand(participant_id=who, event_id=event.id, now=BEFORE_DEADLINE))
    UnbanParticipantUseCase(bans).execute(
        UnbanParticipantCommand(participant_id=who, event_id=event.id)
    )

    assert join_event(events, participations, bans, event, now=BEFORE_DEADLINE, who=who)


def test_three_invites_are_accepted_at_sign_up(events, participations, bans):
    event = add_big_event(events, capacity=10)

    _, participation = join_event(
        events, participations, bans, event, invites=3, now=BEFORE_DEADLINE
    )

    assert participation.invites == 3


def test_four_invites_are_refused_at_sign_up_and_nothing_is_stored(events, participations, bans):
    event = add_big_event(events, capacity=10)

    with pytest.raises(InvalidInvites):
        join_event(events, participations, bans, event, invites=4, now=BEFORE_DEADLINE)

    assert participations.list_for_event(event.id) == []
