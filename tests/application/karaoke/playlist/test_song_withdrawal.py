from dataclasses import replace
from datetime import timedelta

import pytest

from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.use_cases.playlist.request_duet_use_case import RequestDuetUseCase
from application.karaoke.use_cases.playlist.song_withdrawal import (
    remove_playlist,
    withdraw_if_not_singing,
    withdraw_songs,
)
from domain.karaoke.entities.participation_entity import Intent, Placement
from tests.fakes.builders.playlist_builders import (
    AFTER_START,
    BEFORE_DEADLINE,
    SPOTIFY_URL,
    START,
    add,
    add_event,
    singer,
)


def test_going_not_going_removes_the_songs_and_duets_of_that_person(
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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    RequestDuetUseCase(events, participations, bans, songs, duets).execute(
        RequestDuetCommand(
            event_id=event.id, song_id=song.id, requester_id=ana, now=BEFORE_DEADLINE
        )
    )

    withdraw_songs(
        events, songs, duets, participant_id=marie, event_id=event.id, now=BEFORE_DEADLINE
    )

    assert songs.list_for_event(event.id) == []
    assert duets.list_for_songs([song.id]) == []


def test_withdraw_does_not_touch_closed_events(
    events, participations, bans, songs, metadata, duets, participants
):
    past = add_event(events, starts_at=START)
    marie = singer(participations, past, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        past,
        marie,
        SPOTIFY_URL,
        duration_seconds=180,
        now=BEFORE_DEADLINE,
    )

    withdraw_songs(events, songs, duets, participant_id=marie, event_id=past.id, now=AFTER_START)

    assert songs.get(song.id) is not None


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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    RequestDuetUseCase(events, participations, bans, songs, duets).execute(
        RequestDuetCommand(
            event_id=event.id, song_id=song.id, requester_id=ana, now=BEFORE_DEADLINE
        )
    )

    remove_playlist(songs, duets, event_id=event.id)

    assert songs.list_for_event(event.id) == []
    assert duets.list_for_songs([song.id]) == []


def test_leaving_removes_the_duet_requests_the_leaver_made_on_other_songs(
    events, participations, bans, songs, metadata, duets, participants
):
    event = add_event(events, capacity=3, duration_minutes=180)
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    marie_song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        SPOTIFY_URL,
        duration_seconds=180,
    )
    request = RequestDuetUseCase(events, participations, bans, songs, duets).execute(
        RequestDuetCommand(
            event_id=event.id, song_id=marie_song.id, requester_id=ana, now=BEFORE_DEADLINE
        )
    )

    withdraw_songs(events, songs, duets, participant_id=ana, now=BEFORE_DEADLINE, event_id=event.id)

    assert duets.get(request.id) is None
    assert songs.get(marie_song.id) is not None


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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    row = participations.get(event.id, marie)
    participations.update(replace(row, intent=intent, placement=placement))

    withdraw_if_not_singing(
        events,
        participations,
        songs,
        duets,
        event_id=event.id,
        participant_id=marie,
        now=BEFORE_DEADLINE,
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
        SPOTIFY_URL,
        duration_seconds=180,
    )

    withdraw_if_not_singing(
        events,
        participations,
        songs,
        duets,
        event_id=event.id,
        participant_id=marie,
        now=BEFORE_DEADLINE,
    )

    assert songs.get(song.id) is not None
