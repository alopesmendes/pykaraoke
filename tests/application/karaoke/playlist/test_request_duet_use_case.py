import pytest

from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.use_cases.playlist.request_duet_use_case import RequestDuetUseCase
from domain.karaoke.entities.duet_request_entity import DuetStatus
from domain.karaoke.entities.participation_entity import Placement
from domain.karaoke.entities.song_entity import SongProvider
from domain.karaoke.exceptions.duet_request_exceptions import (
    CannotDuetOwnSong,
    DuetAlreadyRequested,
)
from domain.karaoke.exceptions.song_exceptions import NotASinger
from tests.fakes.builders.playlist_builders import (
    BEFORE_DEADLINE,
    OTHER_YOUTUBE_ID,
    OTHER_YOUTUBE_URL,
    add,
    add_event,
    add_person,
    known_track,
    seat,
    singer,
)


def test_a_singer_at_their_share_can_still_ask_for_a_duet(
    events, participations, bans, songs, metadata, duets, participants
):
    event = add_event(events, capacity=2, duration_minutes=60)  # share: 1800 seconds each
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    known_track(metadata, SongProvider.YOUTUBE, OTHER_YOUTUBE_ID, 1800)
    add(events, participations, bans, songs, metadata, event, ana, OTHER_YOUTUBE_URL)
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        "https://youtu.be/aaaaaaaaaaa",
        duration_seconds=60,
    )

    request = RequestDuetUseCase(events, participations, bans, songs, duets).execute(
        RequestDuetCommand(
            event_id=event.id, song_id=song.id, requester_id=ana, now=BEFORE_DEADLINE
        )
    )
    assert request.song_id == song.id
    assert request.status is DuetStatus.PENDING


def test_owner_cannot_duet_their_own_song(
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
    with pytest.raises(CannotDuetOwnSong):
        RequestDuetUseCase(events, participations, bans, songs, duets).execute(
            RequestDuetCommand(
                event_id=event.id, song_id=song.id, requester_id=marie, now=BEFORE_DEADLINE
            )
        )


def test_asking_twice_for_the_same_duet_is_refused(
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
    with pytest.raises(DuetAlreadyRequested):
        RequestDuetUseCase(events, participations, bans, songs, duets).execute(
            RequestDuetCommand(
                event_id=event.id, song_id=song.id, requester_id=ana, now=BEFORE_DEADLINE
            )
        )


def test_a_not_singing_person_cannot_ask_for_a_duet(
    events, participations, bans, songs, metadata, duets, participants, event
):
    marie = singer(participations, event, participants, "marie")
    waiting = seat(
        participations, event, add_person(participants, "ana"), placement=Placement.WAITING
    )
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
    with pytest.raises(NotASinger):
        RequestDuetUseCase(events, participations, bans, songs, duets).execute(
            RequestDuetCommand(
                event_id=event.id, song_id=song.id, requester_id=waiting, now=BEFORE_DEADLINE
            )
        )
