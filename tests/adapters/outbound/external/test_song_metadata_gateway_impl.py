import pytest

from adapters.outbound.external.song_metadata_gateway_impl import (
    SongMetadataGatewayImpl,
    parse_iso_duration,
)
from domain.karaoke.entities.song_entity import SongProvider
from domain.karaoke.exceptions.song_exceptions import SongLookupFailed

YOUTUBE_ID = "dQw4w9WgXcQ"
SPOTIFY_ID = "4uLU6hMCjMI75M1A2tKUQC"


class FakeTransport:
    """Records every call and answers from a script. An exception in the script is raised."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls: list[tuple[str, dict | None]] = []

    def __call__(self, url, headers=None, form=None):  # noqa: ARG002 - the gateway passes it
        self.calls.append((url, form))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def youtube_video(duration="PT3M33S", title="Never Gonna"):
    return {"items": [{"snippet": {"title": title}, "contentDetails": {"duration": duration}}]}


def spotify_token(expires_in=3600):
    return {"access_token": "token-1", "expires_in": expires_in}


def spotify_track(duration_ms=213000, name="Never Gonna"):
    return {"name": name, "duration_ms": duration_ms}


FAKE_KEYS = {"youtube_key": "yt-key", "spotify_id": "sp-id", "spotify_secret": "sp-value"}


def client(transport, **overrides):
    """A client with fake keys. Pass an empty value to simulate a missing key."""
    keys = {**FAKE_KEYS, **overrides}
    return SongMetadataGatewayImpl(
        youtube_api_key=keys["youtube_key"],
        spotify_client_id=keys["spotify_id"],
        spotify_client_secret=keys["spotify_secret"],
        request_json=transport,
    )


@pytest.mark.parametrize(
    ("iso", "seconds"),
    [("PT3M33S", 213), ("PT1H2M3S", 3723), ("PT45S", 45), ("PT10M", 600), ("PT1H", 3600)],
)
def test_iso_durations_become_seconds(iso, seconds):
    assert parse_iso_duration(iso) == seconds


def test_youtube_length_and_title_are_read_from_the_api():
    transport = FakeTransport(youtube_video())

    found = client(transport).fetch(SongProvider.YOUTUBE, YOUTUBE_ID)

    assert found.duration_seconds == 213
    assert found.title == "Never Gonna"
    url, _form = transport.calls[0]
    assert "googleapis.com/youtube/v3/videos" in url
    assert f"id={YOUTUBE_ID}" in url


def test_youtube_without_a_key_fails_without_calling_the_service():
    transport = FakeTransport()
    with pytest.raises(SongLookupFailed):
        client(transport, youtube_key="").fetch(SongProvider.YOUTUBE, YOUTUBE_ID)
    assert transport.calls == []


def test_youtube_video_not_found_fails():
    transport = FakeTransport({"items": []})
    with pytest.raises(SongLookupFailed):
        client(transport).fetch(SongProvider.YOUTUBE, YOUTUBE_ID)


def test_youtube_network_error_fails():
    transport = FakeTransport(OSError("timed out"))
    with pytest.raises(SongLookupFailed):
        client(transport).fetch(SongProvider.YOUTUBE, YOUTUBE_ID)


def test_spotify_length_and_title_come_from_the_track():
    transport = FakeTransport(spotify_token(), spotify_track())

    found = client(transport).fetch(SongProvider.SPOTIFY, SPOTIFY_ID)

    assert found.duration_seconds == 213
    assert found.title == "Never Gonna"


def test_spotify_token_is_reused_for_the_next_lookup():
    transport = FakeTransport(spotify_token(), spotify_track(), spotify_track(duration_ms=60000))
    spotify = client(transport)

    spotify.fetch(SongProvider.SPOTIFY, SPOTIFY_ID)
    second = spotify.fetch(SongProvider.SPOTIFY, SPOTIFY_ID)

    assert second.duration_seconds == 60
    token_calls = [url for url, _ in transport.calls if "accounts.spotify.com" in url]
    assert len(token_calls) == 1


def test_spotify_without_credentials_fails_without_calling_the_service():
    transport = FakeTransport()
    with pytest.raises(SongLookupFailed):
        client(transport, spotify_id="").fetch(SongProvider.SPOTIFY, SPOTIFY_ID)
    assert transport.calls == []


def test_spotify_track_not_found_fails():
    transport = FakeTransport(spotify_token(), OSError("404"))
    with pytest.raises(SongLookupFailed):
        client(transport).fetch(SongProvider.SPOTIFY, SPOTIFY_ID)
