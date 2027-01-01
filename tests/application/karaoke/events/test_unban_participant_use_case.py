import uuid

import pytest

from application.karaoke.commands.events.ban_participant_command import BanParticipantCommand
from application.karaoke.commands.events.unban_participant_command import UnbanParticipantCommand
from application.karaoke.use_cases.events.ban_participant_use_case import BanParticipantUseCase
from application.karaoke.use_cases.events.unban_participant_use_case import UnbanParticipantUseCase
from domain.karaoke.entities.participation_entity import Placement
from domain.karaoke.exceptions.ban_exceptions import BanNotFound
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE
from tests.fakes.security.fake_token_issuer import FakeTokenIssuer


def test_unban_does_not_restore_the_placement_that_was_lost(
    events, participations, bans, songs, duets, participants
):
    event = add_big_event(events)
    who, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    BanParticipantUseCase(
        events, participations, bans, FakeTokenIssuer(), songs, duets, participants
    ).execute(BanParticipantCommand(participant_id=who, event_id=event.id, now=BEFORE_DEADLINE))

    UnbanParticipantUseCase(bans).execute(
        UnbanParticipantCommand(participant_id=who, event_id=event.id)
    )

    assert participations.get(event.id, who).placement is Placement.REFUSED


def test_unban_without_a_ban_is_not_found(bans):
    with pytest.raises(BanNotFound):
        UnbanParticipantUseCase(bans).execute(
            UnbanParticipantCommand(participant_id=uuid.uuid4(), event_id=None)
        )
