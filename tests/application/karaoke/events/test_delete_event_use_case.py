import uuid

import pytest

from application.karaoke.commands.events.ban_participant_command import BanParticipantCommand
from application.karaoke.commands.events.delete_event_command import DeleteEventCommand
from application.karaoke.use_cases.events.ban_participant_use_case import BanParticipantUseCase
from application.karaoke.use_cases.events.delete_event_use_case import DeleteEventUseCase
from domain.karaoke.exceptions.event_exceptions import EventStarted
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_START, BEFORE_DEADLINE
from tests.fakes.security.fake_token_issuer import FakeTokenIssuer


def test_delete_before_the_start_removes_the_event_its_participations_and_its_bans(
    events, participations, bans, songs, duets, participants
):
    event = add_big_event(events)
    who, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)
    BanParticipantUseCase(
        events, participations, bans, FakeTokenIssuer(), songs, duets, participants
    ).execute(
        BanParticipantCommand(participant_id=uuid.uuid4(), event_id=event.id, now=BEFORE_DEADLINE)
    )

    DeleteEventUseCase(events, participations, bans, songs, duets).execute(
        DeleteEventCommand(event_id=event.id, now=BEFORE_DEADLINE)
    )

    assert events.get(event.id) is None
    assert participations.get(event.id, who) is None
    assert not bans.is_banned_from(uuid.uuid4(), event.id)


def test_delete_after_the_start_is_refused(events, participations, bans, songs, duets):
    event = add_big_event(events)

    with pytest.raises(EventStarted):
        DeleteEventUseCase(events, participations, bans, songs, duets).execute(
            DeleteEventCommand(event_id=event.id, now=AFTER_START)
        )
    assert events.get(event.id) is not None
