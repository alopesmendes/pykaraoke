from dataclasses import replace

import pytest

from application.karaoke.commands.playlist.withdraw_songs_if_not_singing_command import (
    WithdrawSongsIfNotSingingCommand,
)
from application.karaoke.use_cases.playlist.withdraw_songs_if_not_singing_use_case import (
    WithdrawSongsIfNotSingingUseCase,
)
from domain.karaoke.entities.participation_entity import Intent, Placement
from tests.fakes.builders.playlist_builders import (
    BEFORE_DEADLINE,
    OTHER_YOUTUBE_URL,
    add,
    singer,
)


@pytest.mark.parametrize(
    ("intent", "placement"),
    [(Intent.NOT_GOING, Placement.ACCEPTED), (Intent.GOING, Placement.REFUSED)],
)
def test_not_going_or_refused_loses_the_songs(
    events, participations, bans, songs, metadata, duets, participants, event, intent, placement
):
    marie = singer(participations, event, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        OTHER_YOUTUBE_URL,
        duration_seconds=180,
    )
    row = participations.get(event.id, marie)
    participations.update(replace(row, intent=intent, placement=placement))

    WithdrawSongsIfNotSingingUseCase(events, participations, songs, duets).execute(
        WithdrawSongsIfNotSingingCommand(
            event_id=event.id,
            participant_id=marie,
            now=BEFORE_DEADLINE,
        )
    )

    assert songs.get(song.id) is None


def test_going_and_accepted_keeps_the_songs(
    events, participations, bans, songs, metadata, duets, participants, event
):
    marie = singer(participations, event, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        OTHER_YOUTUBE_URL,
        duration_seconds=180,
    )

    WithdrawSongsIfNotSingingUseCase(events, participations, songs, duets).execute(
        WithdrawSongsIfNotSingingCommand(
            event_id=event.id,
            participant_id=marie,
            now=BEFORE_DEADLINE,
        )
    )

    assert songs.get(song.id) is not None
