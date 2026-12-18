import uuid

import pytest

from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.entities.song_entity import SongProvider
from domain.karaoke.exceptions.ban_exceptions import BannedFromEvent
from domain.karaoke.exceptions.event_exceptions import EventClosed
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound
from domain.karaoke.exceptions.song_exceptions import (
    DurationRequired,
    InvalidSongDuration,
    InvalidSongUrl,
    NotASinger,
    SongAlreadyAdded,
    TimeShareReached,
)
from tests.fakes.builders.playlist_builders import (
    AFTER_START,
    BEFORE_DEADLINE,
    OTHER_YOUTUBE_ID,
    OTHER_YOUTUBE_URL,
    START,
    YOUTUBE_ID,
    YOUTUBE_URL,
    add,
    add_event,
    add_person,
    known_track,
    seat,
    singer,
)


def test_accepted_going_singer_adds_a_song_with_the_looked_up_length(
    events, participations, bans, songs, metadata, participants, event
):
    known_track(metadata, SongProvider.YOUTUBE, YOUTUBE_ID, 213, "Never Gonna")
    who = singer(participations, event, participants, "marie")

    song = add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL)

    assert song.duration_seconds == 213
    assert song.title == "Never Gonna"
    assert song.provider is SongProvider.YOUTUBE
    assert song.external_id == YOUTUBE_ID


def test_waiting_singer_cannot_add_a_song(
    events, participations, bans, songs, metadata, participants, event
):
    who = seat(participations, event, add_person(participants, "ana"), placement=Placement.WAITING)
    with pytest.raises(NotASinger):
        add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL)


def test_not_going_singer_cannot_add_a_song(
    events, participations, bans, songs, metadata, participants, event
):
    who = seat(participations, event, add_person(participants, "ana"), intent=Intent.NOT_GOING)
    with pytest.raises(NotASinger):
        add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL)


def test_non_participant_cannot_add_a_song(events, participations, bans, songs, metadata, event):
    with pytest.raises(ParticipationNotFound):
        add(events, participations, bans, songs, metadata, event, uuid.uuid4(), YOUTUBE_URL)


def test_banned_singer_cannot_add_a_song(
    events, participations, bans, songs, metadata, participants, event
):

    who = singer(participations, event, participants, "marie")
    bans.add(Ban(participant_id=who, event_id=event.id, created_at=START))
    with pytest.raises(BannedFromEvent):
        add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL)


def test_closed_event_refuses_a_song(events, participations, bans, songs, metadata, participants):
    event = add_event(events, starts_at=START)
    who = singer(participations, event, participants, "marie")
    with pytest.raises(EventClosed):
        add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL, now=AFTER_START)


def test_invalid_link_is_refused(
    events, participations, bans, songs, metadata, participants, event
):
    who = singer(participations, event, participants, "marie")
    with pytest.raises(InvalidSongUrl):
        add(events, participations, bans, songs, metadata, event, who, "https://example.com/x")


def test_same_song_again_is_refused_with_the_existing_id(
    events, participations, bans, songs, metadata, participants, event
):
    known_track(metadata, SongProvider.YOUTUBE, YOUTUBE_ID, 200)
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    first = add(events, participations, bans, songs, metadata, event, marie, YOUTUBE_URL)

    with pytest.raises(SongAlreadyAdded) as refused:
        add(events, participations, bans, songs, metadata, event, ana, YOUTUBE_URL)

    assert refused.value.song_id == first.id


def test_same_video_in_another_link_form_is_the_same_song(
    events, participations, bans, songs, metadata, participants, event
):
    known_track(metadata, SongProvider.YOUTUBE, YOUTUBE_ID, 200)
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    add(events, participations, bans, songs, metadata, event, marie, YOUTUBE_URL)

    with pytest.raises(SongAlreadyAdded):
        add(
            events,
            participations,
            bans,
            songs,
            metadata,
            event,
            ana,
            f"https://youtu.be/{YOUTUBE_ID}",
        )


def test_manual_length_is_used_when_the_lookup_fails(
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
        title="Typed by hand",
    )
    assert song.duration_seconds == 180
    assert song.title == "Typed by hand"


def test_no_lookup_and_no_length_is_refused_with_duration_required(
    events, participations, bans, songs, metadata, participants, event
):
    who = singer(participations, event, participants, "marie")
    with pytest.raises(DurationRequired):
        add(events, participations, bans, songs, metadata, event, who, OTHER_YOUTUBE_URL)


def test_manual_length_outside_the_bounds_is_refused(
    events, participations, bans, songs, metadata, participants, event
):
    who = singer(participations, event, participants, "marie")
    with pytest.raises(InvalidSongDuration):
        add(
            events,
            participations,
            bans,
            songs,
            metadata,
            event,
            who,
            OTHER_YOUTUBE_URL,
            duration_seconds=5,
        )


def test_soft_limit_lets_the_crossing_song_in_then_refuses_the_next(
    events, participations, bans, songs, metadata, participants
):
    # 180 minutes for 3 singers gives each a 3600-second share.
    event = add_event(events, capacity=3, duration_minutes=180)
    who = singer(participations, event, participants, "marie")
    known_track(metadata, SongProvider.YOUTUBE, OTHER_YOUTUBE_ID, 3000)
    add(events, participations, bans, songs, metadata, event, who, OTHER_YOUTUBE_URL)
    # 3000 is below the share, so this 1000-second song goes over it, and that is allowed.
    add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        who,
        "https://youtu.be/aaaaaaaaaaa",
        duration_seconds=1000,
        title="Big one",
    )
    # Now the singer is at 4000, over the share of 3600: the next song is refused.
    with pytest.raises(TimeShareReached):
        add(
            events,
            participations,
            bans,
            songs,
            metadata,
            event,
            who,
            "https://youtu.be/bbbbbbbbbbb",
            duration_seconds=60,
        )


def test_share_before_the_deadline_uses_capacity(
    events, participations, bans, songs, metadata, participants
):
    # Before the deadline, 3 is the number of singers even with 1 accepted.
    event = add_event(events, capacity=3, duration_minutes=60, deadline=START)
    who = singer(participations, event, participants, "marie")
    add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        who,
        OTHER_YOUTUBE_URL,
        duration_seconds=1200,
        now=BEFORE_DEADLINE,
    )
    # Share is 3600 / 3 = 1200 seconds: at the share, so refused.
    with pytest.raises(TimeShareReached):
        add(
            events,
            participations,
            bans,
            songs,
            metadata,
            event,
            who,
            "https://youtu.be/ccccccccccc",
            duration_seconds=60,
            now=BEFORE_DEADLINE,
        )
