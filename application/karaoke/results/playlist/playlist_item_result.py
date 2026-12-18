from dataclasses import dataclass

from domain.karaoke.entities.song_entity import Song


@dataclass(frozen=True)
class PlaylistItem:
    song: Song
    owner_pseudo: str
    co_singers: list[str]
    is_mine: bool
