from dataclasses import dataclass

from domain.karaoke.entities.song_entity import SongProvider


@dataclass(frozen=True)
class ResolveSongDetailsQuery:
    provider: SongProvider
    external_id: str
    duration_seconds: int | None = None
    title: str | None = None
