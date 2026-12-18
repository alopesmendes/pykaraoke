"""Song lengths from YouTube and Spotify. The only code that calls those services.

Only the track id from a link reaches these calls. Both hosts are fixed https addresses.
A missing key or any failure raises SongLookupFailed, and the singer then types the length.
"""

import base64
import json
import re
import time
from collections.abc import Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from application.karaoke.ports.gateways.song_metadata_gateway import (
    SongMetadata,
    SongMetadataGateway,
)
from domain.karaoke.entities.song_entity import SongProvider
from domain.karaoke.exceptions.song_exceptions import SongLookupFailed

TIMEOUT_SECONDS = 5
YOUTUBE_VIDEOS = "https://www.googleapis.com/youtube/v3/videos"
SPOTIFY_TOKEN = "https://accounts.spotify.com/api/token"  # noqa: S105  # nosec B105 (a URL)
SPOTIFY_TRACK = "https://api.spotify.com/v1/tracks/{track_id}"
_ISO_DURATION = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")
_TOKEN_MARGIN_SECONDS = 60

RequestJson = Callable[..., dict[str, object]]


def parse_iso_duration(text: str) -> int:
    """Turn a YouTube duration such as PT1H2M3S into seconds."""
    match = _ISO_DURATION.match(text)
    if match is None or not any(match.groups()):
        raise SongLookupFailed(text)
    hours, minutes, seconds = (int(part or 0) for part in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def _request_json(
    url: str, headers: dict[str, str] | None = None, form: dict[str, str] | None = None
) -> dict[str, object]:
    data = urlencode(form).encode() if form is not None else None
    request = Request(url, data=data, headers=headers or {})  # noqa: S310  (fixed https hosts)
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310  # nosec B310
        return json.loads(response.read())


class SongMetadataGatewayImpl(SongMetadataGateway):
    def __init__(
        self,
        *,
        youtube_api_key: str,
        spotify_client_id: str,
        spotify_client_secret: str,
        request_json: RequestJson = _request_json,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._youtube_key = youtube_api_key
        self._spotify_id = spotify_client_id
        self._spotify_secret = spotify_client_secret
        self._request_json = request_json
        self._clock = clock
        self._token: str | None = None
        self._token_expires_at = 0.0

    def fetch(self, provider: SongProvider, external_id: str) -> SongMetadata:
        try:
            if provider is SongProvider.YOUTUBE:
                return self._youtube(external_id)
            return self._spotify(external_id)
        except SongLookupFailed:
            raise
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise SongLookupFailed(external_id) from exc

    def _youtube(self, video_id: str) -> SongMetadata:
        if not self._youtube_key:
            raise SongLookupFailed("YOUTUBE_API_KEY is not set")
        query = urlencode(
            {"part": "snippet,contentDetails", "id": video_id, "key": self._youtube_key}
        )
        items = self._request_json(f"{YOUTUBE_VIDEOS}?{query}").get("items") or []
        if not items:
            raise SongLookupFailed(video_id)
        item = items[0]
        return SongMetadata(
            title=item["snippet"]["title"],
            duration_seconds=parse_iso_duration(item["contentDetails"]["duration"]),
        )

    def _spotify(self, track_id: str) -> SongMetadata:
        if not (self._spotify_id and self._spotify_secret):
            raise SongLookupFailed("SPOTIFY_CLIENT_ID or SPOTIFY_CLIENT_SECRET is not set")
        headers = {"Authorization": f"Bearer {self._spotify_token()}"}
        track = self._request_json(SPOTIFY_TRACK.format(track_id=track_id), headers=headers)
        return SongMetadata(title=track["name"], duration_seconds=track["duration_ms"] // 1000)

    def _spotify_token(self) -> str:
        """Client-credentials token, kept until shortly before it expires."""
        now = self._clock()
        if self._token is not None and now < self._token_expires_at:
            return self._token
        basic = base64.b64encode(f"{self._spotify_id}:{self._spotify_secret}".encode()).decode()
        body = self._request_json(
            SPOTIFY_TOKEN,
            headers={"Authorization": f"Basic {basic}"},
            form={"grant_type": "client_credentials"},
        )
        self._token = body["access_token"]
        self._token_expires_at = now + int(body["expires_in"]) - _TOKEN_MARGIN_SECONDS
        return self._token
