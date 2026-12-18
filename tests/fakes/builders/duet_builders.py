"""Shared setup for tests."""

import uuid

from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.use_cases.playlist.request_duet_use_case import RequestDuetUseCase
from domain.karaoke.entities.song_entity import Song, SongProvider
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE, START


def song_of(songs, event, owner, title="Track"):
    song = Song(
        id=uuid.uuid4(),
        event_id=event.id,
        owner_id=owner,
        provider=SongProvider.YOUTUBE,
        external_id=uuid.uuid4().hex[:11],
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        title=title,
        duration_seconds=200,
        added_at=START,
    )
    songs.add(song)
    return song


def ask(events, participations, bans, songs, duets, event, song, who):
    return RequestDuetUseCase(events, participations, bans, songs, duets).execute(
        RequestDuetCommand(
            event_id=event.id, song_id=song.id, requester_id=who, now=BEFORE_DEADLINE
        )
    )
