import pytest

from application.karaoke.commands.playlist.update_song_command import UpdateSongCommand
from application.karaoke.use_cases.playlist.update_song_use_case import UpdateSongUseCase
from domain.karaoke.entities.song_entity import SongProvider
from domain.karaoke.exceptions.song_exceptions import NotSongOwner, SongAlreadyAdded
from tests.fakes.builders.playlist_builders import (
    BEFORE_DEADLINE,
    OTHER_YOUTUBE_URL,
    YOUTUBE_ID,
    YOUTUBE_URL,
    add,
    known_track,
    singer,
)


def test_owner_can_change_the_title_and_length_of_their_song(
    events, participations, bans, songs, metadata, participants, event
):
    who = singer(participations, event, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        who,
        OTHER_YOUTUBE_URL,
        duration_seconds=180,
    )

    updated = UpdateSongUseCase(events, participations, bans, songs, metadata).execute(
        UpdateSongCommand(
            event_id=event.id,
            song_id=song.id,
            owner_id=who,
            now=BEFORE_DEADLINE,
            duration_seconds=200,
            title="Renamed",
        )
    )

    assert updated.duration_seconds == 200
    assert updated.title == "Renamed"


def test_another_singer_cannot_change_a_song(
    events, participations, bans, songs, metadata, participants, event
):
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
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

    with pytest.raises(NotSongOwner):
        UpdateSongUseCase(events, participations, bans, songs, metadata).execute(
            UpdateSongCommand(
                event_id=event.id,
                song_id=song.id,
                owner_id=ana,
                now=BEFORE_DEADLINE,
                title="Mine now",
            )
        )


def test_changing_the_link_to_a_song_already_there_is_refused(
    events, participations, bans, songs, metadata, participants, event
):
    known_track(metadata, SongProvider.YOUTUBE, YOUTUBE_ID, 200)
    marie = singer(participations, event, participants, "marie")
    first = add(events, participations, bans, songs, metadata, event, marie, YOUTUBE_URL)
    second = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        OTHER_YOUTUBE_URL,
        duration_seconds=90,
    )

    with pytest.raises(SongAlreadyAdded) as refused:
        UpdateSongUseCase(events, participations, bans, songs, metadata).execute(
            UpdateSongCommand(
                event_id=event.id,
                song_id=second.id,
                owner_id=marie,
                now=BEFORE_DEADLINE,
                url=YOUTUBE_URL,
            )
        )
    assert refused.value.song_id == first.id
