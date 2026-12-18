"""Song lengths from YouTube. The only code that calls that service.

Only the video id from a link reaches this call. The host is a fixed https address.
A missing key or any failure raises SongLookupFailed, and the singer then types the length.
"""

import json
import re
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
_ISO_DURATION = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")

RequestJson = Callable[..., dict[str, object]]


def parse_iso_duration(text: str) -> int:
    """Turn a YouTube duration such as PT1H2M3S into seconds."""
    match = _ISO_DURATION.match(text)
    if match is None or not any(match.groups()):
        raise SongLookupFailed(text)
    hours, minutes, seconds = (int(part or 0) for part in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def _request_json(url: str) -> dict[str, object]:
    request = Request(url)  # noqa: S310  (fixed https host)
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310  # nosec B310
        return json.loads(response.read())


class SongMetadataGatewayImpl(SongMetadataGateway):
    def __init__(
        self,
        *,
        youtube_api_key: str,
        request_json: RequestJson = _request_json,
    ) -> None:
        self._youtube_key = youtube_api_key
        self._request_json = request_json

    def fetch(self, provider: SongProvider, external_id: str) -> SongMetadata:
        try:
            return self._youtube(external_id)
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
