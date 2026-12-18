"""Playlist rules: song links, time shares and the soft limit. Plain Python, no framework imports.

A song's time is the only thing the budget counts. The link is parsed for its id, never fetched."""

import re
from collections.abc import Iterable
from datetime import datetime
from urllib.parse import parse_qs, urlparse
from uuid import UUID

from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.song_exceptions import (
    InvalidSongDuration,
    InvalidSongUrl,
    TimeShareReached,
)

MIN_MANUAL_SECONDS = 10


MAX_MANUAL_SECONDS = 1200


AVERAGE_SONG_SECONDS = 210


_YOUTUBE_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


_SPOTIFY_URI = re.compile(r"^spotify:track:([A-Za-z0-9]{22})$")


_SPOTIFY_PATH = re.compile(r"^/(?:intl-[a-z]{2}/)?track/([A-Za-z0-9]{22})$")


_YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}


_SPOTIFY_HOSTS = {"open.spotify.com"}


def parse_song_url(url: str) -> tuple[SongProvider, str]:
    """Return the provider and the track id from a YouTube or Spotify track link."""
    text = url.strip()
    spotify_uri = _SPOTIFY_URI.match(text)
    if spotify_uri:
        return SongProvider.SPOTIFY, spotify_uri.group(1)

    try:
        parts = urlparse(text)
    except ValueError as exc:  # e.g. an unclosed IPv6 bracket
        raise InvalidSongUrl(url) from exc
    host = parts.hostname or ""
    if host in _SPOTIFY_HOSTS:
        match = _SPOTIFY_PATH.match(parts.path)
        if match:
            return SongProvider.SPOTIFY, match.group(1)
        raise InvalidSongUrl(url)

    if host == "youtu.be":
        video = parts.path.lstrip("/")
    elif host in _YOUTUBE_HOSTS and parts.path.startswith("/shorts/"):
        video = parts.path.removeprefix("/shorts/")
    elif host in _YOUTUBE_HOSTS and parts.path == "/watch":
        video = parse_qs(parts.query).get("v", [""])[0]
    else:
        raise InvalidSongUrl(url)

    if not _YOUTUBE_ID.match(video):
        raise InvalidSongUrl(url)
    return SongProvider.YOUTUBE, video


def check_manual_duration(seconds: int) -> None:
    if not MIN_MANUAL_SECONDS <= seconds <= MAX_MANUAL_SECONDS:
        raise InvalidSongDuration(f"{MIN_MANUAL_SECONDS} to {MAX_MANUAL_SECONDS} seconds")


def singer_count(event: Event, *, accepted_going: int, now: datetime) -> int:
    """Before the sign-up deadline the admin's capacity is used. After it, the real headcount."""
    if now < event.signup_deadline:
        return event.capacity
    return max(1, accepted_going)


def time_share_seconds(event: Event, singers: int) -> int:
    return event.duration_minutes * 60 // singers


def used_seconds(songs: Iterable[Song], owner_id: UUID) -> int:
    return sum(song.duration_seconds for song in songs if song.owner_id == owner_id)


def check_share_open(*, used: int, share: int) -> None:
    """Soft limit: a singer below the share may add a song, even one that goes over it."""
    if used >= share:
        raise TimeShareReached(str(share))


def approx_songs(share: int) -> int:
    return share // AVERAGE_SONG_SECONDS
