from datetime import timedelta

import pytest

from application.karaoke.commands.playlist.delete_song_command import DeleteSongCommand
from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.use_cases.playlist.delete_song_use_case import DeleteSongUseCase
from application.karaoke.use_cases.playlist.request_duet_use_case import RequestDuetUseCase
from domain.karaoke.exceptions.song_exceptions import NotSongOwner, SongNotFound
from tests.fakes.builders.playlist_builders import (
    BEFORE_DEADLINE,
    OTHER_YOUTUBE_URL,
    START,
    add,
    add_event,
    singer,
)


def test_another_singer_cannot_delete_a_song(
    events, participations, bans, songs, metadata, duets, participants, event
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
        DeleteSongUseCase(events, songs, duets).execute(
            DeleteSongCommand(event_id=event.id, song_id=song.id, owner_id=ana, now=BEFORE_DEADLINE)
        )
    assert songs.get(song.id) is not None


def test_owner_deletes_their_song_and_its_duet_requests(
    events, participations, bans, songs, metadata, duets, participants, event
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
    RequestDuetUseCase(events, participations, bans, songs, duets).execute(
        RequestDuetCommand(
            event_id=event.id, song_id=song.id, requester_id=ana, now=BEFORE_DEADLINE
        )
    )

    DeleteSongUseCase(events, songs, duets).execute(
        DeleteSongCommand(event_id=event.id, song_id=song.id, owner_id=marie, now=BEFORE_DEADLINE)
    )

    assert songs.get(song.id) is None
    assert duets.list_for_songs([song.id]) == []


def test_a_song_in_another_event_is_not_found_here(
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
    other = add_event(events, starts_at=START + timedelta(days=30))

    with pytest.raises(SongNotFound):
        DeleteSongUseCase(events, songs, duets).execute(
            DeleteSongCommand(
                event_id=other.id, song_id=song.id, owner_id=marie, now=BEFORE_DEADLINE
            )
        )
