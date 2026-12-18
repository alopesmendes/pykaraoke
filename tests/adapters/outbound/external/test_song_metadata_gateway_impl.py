import pytest

from adapters.outbound.external.song_metadata_gateway_impl import (
    SongMetadataGatewayImpl,
    parse_iso_duration,
)
from domain.karaoke.entities.song_entity import SongProvider
from domain.karaoke.exceptions.song_exceptions import SongLookupFailed

YOUTUBE_ID = "dQw4w9WgXcQ"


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


FAKE_KEYS = {"youtube_key": "yt-key"}


def client(transport, **overrides):
    """A client with fake keys. Pass an empty value to simulate a missing key."""
    keys = {**FAKE_KEYS, **overrides}
    return SongMetadataGatewayImpl(
        youtube_api_key=keys["youtube_key"],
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
