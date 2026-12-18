from datetime import timedelta

from application.karaoke.commands.playlist.remove_playlist_command import RemovePlaylistCommand
from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.use_cases.playlist.remove_playlist_use_case import RemovePlaylistUseCase
from application.karaoke.use_cases.playlist.request_duet_use_case import RequestDuetUseCase
from tests.fakes.builders.playlist_builders import (
    BEFORE_DEADLINE,
    OTHER_YOUTUBE_URL,
    START,
    add,
    add_event,
    singer,
)


def test_remove_playlist_clears_its_songs_and_duet_requests(
    events, participations, bans, songs, metadata, duets, participants
):
    event = add_event(events, starts_at=START + timedelta(days=3))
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

    RemovePlaylistUseCase(songs, duets).execute(RemovePlaylistCommand(event_id=event.id))

    assert songs.list_for_event(event.id) == []
    assert duets.list_for_songs([song.id]) == []
