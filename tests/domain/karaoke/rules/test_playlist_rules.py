import uuid
from datetime import UTC, datetime, timedelta

import pytest

from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.song_exceptions import (
    InvalidSongDuration,
    InvalidSongUrl,
    TimeShareReached,
)
from domain.karaoke.rules.playlist_rules import (
    approx_songs,
    check_manual_duration,
    check_share_open,
    parse_song_url,
    singer_count,
    time_share_seconds,
    used_seconds,
)

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)
DEADLINE = START - timedelta(days=1)


def make_event(*, capacity=5, duration_minutes=180) -> Event:
    return Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=START,
        capacity=capacity,
        signup_deadline=DEADLINE,
        duration_minutes=duration_minutes,
    )


def make_song(owner_id, seconds, *, external_id="x") -> Song:
    return Song(
        id=uuid.uuid4(),
        event_id=uuid.uuid4(),
        owner_id=owner_id,
        provider=SongProvider.YOUTUBE,
        external_id=external_id,
        url=f"https://youtu.be/{external_id}",
        title="Song",
        duration_seconds=seconds,
        added_at=START,
    )


# Song links: only the id is read, the URL is never fetched.


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", (SongProvider.YOUTUBE, "dQw4w9WgXcQ")),
        ("https://youtu.be/dQw4w9WgXcQ", (SongProvider.YOUTUBE, "dQw4w9WgXcQ")),
        ("https://music.youtube.com/watch?v=dQw4w9WgXcQ", (SongProvider.YOUTUBE, "dQw4w9WgXcQ")),
        ("https://www.youtube.com/shorts/dQw4w9WgXcQ", (SongProvider.YOUTUBE, "dQw4w9WgXcQ")),
        (
            "https://open.spotify.com/track/4uLU6hMCjMI75M1A2tKUQC",
            (SongProvider.SPOTIFY, "4uLU6hMCjMI75M1A2tKUQC"),
        ),
        (
            "https://open.spotify.com/intl-fr/track/4uLU6hMCjMI75M1A2tKUQC?si=abc",
            (SongProvider.SPOTIFY, "4uLU6hMCjMI75M1A2tKUQC"),
        ),
        ("spotify:track:4uLU6hMCjMI75M1A2tKUQC", (SongProvider.SPOTIFY, "4uLU6hMCjMI75M1A2tKUQC")),
    ],
)
def test_accepted_song_links_give_provider_and_id(url, expected):
    assert parse_song_url(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/watch?v=dQw4w9WgXcQ",
        "https://www.youtube.com/playlist?list=PL123",
        "https://open.spotify.com/album/4uLU6hMCjMI75M1A2tKUQC",
        "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M",
        "https://www.youtube.com/watch?v=",
        "not a link",
        "http://[",
        "",
    ],
)
def test_other_links_are_refused(url):
    with pytest.raises(InvalidSongUrl):
        parse_song_url(url)


# Manual duration, when the lookup is not available.


def test_manual_duration_within_bounds_is_accepted():
    check_manual_duration(10)
    check_manual_duration(1200)


@pytest.mark.parametrize("seconds", [9, 0, -5, 1201])
def test_manual_duration_outside_bounds_is_refused(seconds):
    with pytest.raises(InvalidSongDuration):
        check_manual_duration(seconds)


# Time share: the admin fixes the length and the singers.


def test_share_before_the_deadline_uses_capacity():
    event = make_event(capacity=6, duration_minutes=180)
    singers = singer_count(event, accepted_going=0, now=DEADLINE - timedelta(days=2))
    assert singers == 6
    assert time_share_seconds(event, singers) == 180 * 60 // 6


def test_share_after_the_deadline_uses_accepted_going_count():
    event = make_event(capacity=6, duration_minutes=180)
    singers = singer_count(event, accepted_going=4, now=DEADLINE + timedelta(hours=1))
    assert singers == 4
    assert time_share_seconds(event, singers) == 180 * 60 // 4


def test_share_after_the_deadline_never_divides_by_zero():
    event = make_event(capacity=6)
    assert singer_count(event, accepted_going=0, now=DEADLINE + timedelta(hours=1)) == 1


def test_used_seconds_counts_only_the_owners_songs():
    me, other = uuid.uuid4(), uuid.uuid4()
    songs = [make_song(me, 200), make_song(me, 100), make_song(other, 500)]
    assert used_seconds(songs, me) == 300


# Soft limit: a singer under the share may add one more song, even if it goes over.


def test_a_singer_below_the_share_may_add_a_song():
    check_share_open(used=599, share=600)


def test_a_singer_at_the_share_may_not_add_a_song():
    with pytest.raises(TimeShareReached):
        check_share_open(used=600, share=600)


def test_a_singer_over_the_share_may_not_add_a_song():
    with pytest.raises(TimeShareReached):
        check_share_open(used=700, share=600)


def test_approx_songs_uses_the_average_song_length():
    assert approx_songs(share=210 * 10) == 10
    assert approx_songs(share=0) == 0
