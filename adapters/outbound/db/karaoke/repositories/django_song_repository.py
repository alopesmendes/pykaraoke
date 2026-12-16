import uuid

from django.db import IntegrityError, transaction

from adapters.outbound.db.karaoke.models.song_model import SongModel
from application.karaoke.ports.repositories.song_repository import SongRepository
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.song_exceptions import SongAlreadyAdded


def _song_to_entity(row: SongModel) -> Song:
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


class DjangoSongRepository(SongRepository):
    @classmethod
    def add(cls, song: Song) -> None:
        try:
            with transaction.atomic():
                SongModel.objects.create(
                    id=song.id,
                    event_id=song.event_id,
                    owner_id=song.owner_id,
                    provider=song.provider.value,
                    external_id=song.external_id,
                    url=song.url,
                    title=song.title[:300],
                    duration_seconds=song.duration_seconds,
                    added_at=song.added_at,
                )
        except IntegrityError as exc:
            # Look the song up rather than parse the error: SQLite and Postgres word it differently.
            existing = SongModel.objects.filter(
                event_id=song.event_id,
                provider=song.provider.value,
                external_id=song.external_id,
            ).first()
            if existing is None:
                raise
            raise SongAlreadyAdded(existing.id) from exc

    @classmethod
    def get(cls, song_id: uuid.UUID) -> Song | None:
        row = SongModel.objects.filter(id=song_id).first()
        return None if row is None else _song_to_entity(row)

    @classmethod
    def update(cls, song: Song) -> None:
        SongModel.objects.filter(id=song.id).update(
            provider=song.provider.value,
            external_id=song.external_id,
            url=song.url,
            title=song.title[:300],
            duration_seconds=song.duration_seconds,
        )

    @classmethod
    def delete(cls, song_id: uuid.UUID) -> None:
        SongModel.objects.filter(id=song_id).delete()

    @classmethod
    def find_by_external(
        cls, event_id: uuid.UUID, provider: SongProvider, external_id: str
    ) -> Song | None:
        row = SongModel.objects.filter(
            event_id=event_id, provider=provider.value, external_id=external_id
        ).first()
        return None if row is None else _song_to_entity(row)

    @classmethod
    def list_for_owner(cls, event_id: uuid.UUID, owner_id: uuid.UUID) -> list[Song]:
        rows = SongModel.objects.filter(event_id=event_id, owner_id=owner_id)
        return [_song_to_entity(row) for row in rows]

    @classmethod
    def list_for_event(cls, event_id: uuid.UUID) -> list[Song]:
        return [_song_to_entity(row) for row in SongModel.objects.filter(event_id=event_id)]

    @classmethod
    def list_for_participant(cls, participant_id: uuid.UUID) -> list[Song]:
        return [_song_to_entity(row) for row in SongModel.objects.filter(owner_id=participant_id)]

    @classmethod
    def list_page(cls, event_id: uuid.UUID, *, limit: int, offset: int) -> list[Song]:
        rows = SongModel.objects.filter(event_id=event_id)[offset : offset + limit]
        return [_song_to_entity(row) for row in rows]

    @classmethod
    def count(cls, event_id: uuid.UUID) -> int:
        return SongModel.objects.filter(event_id=event_id).count()

    @classmethod
    def delete_for_event(cls, event_id: uuid.UUID) -> None:
        SongModel.objects.filter(event_id=event_id).delete()
