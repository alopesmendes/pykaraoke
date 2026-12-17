from adapters.outbound.db.karaoke.models.song_model import SongModel
from domain.karaoke.entities.song_entity import Song, SongProvider


def to_song_entity(row: SongModel) -> Song:
    return Song(
        id=row.id,
        event_id=row.event_id,
        owner_id=row.owner_id,
        provider=SongProvider(row.provider),
        external_id=row.external_id,
        url=row.url,
        title=row.title,
        duration_seconds=row.duration_seconds,
        added_at=row.added_at,
    )
