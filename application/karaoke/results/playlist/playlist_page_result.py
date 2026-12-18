from dataclasses import dataclass

from application.karaoke.results.playlist.playlist_item_result import PlaylistItem


@dataclass(frozen=True)
class PlaylistPage:
    count: int
    page: int
    page_size: int
    items: list[PlaylistItem]
