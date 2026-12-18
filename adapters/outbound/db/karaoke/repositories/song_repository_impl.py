import uuid

from django.db import IntegrityError, transaction

from adapters.outbound.db.karaoke.mappers.song_mapper import to_song_entity
from adapters.outbound.db.karaoke.models.song_model import SongModel
from application.karaoke.ports.repositories.song_repository import SongRepository
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.song_exceptions import SongAlreadyAdded


class SongRepositoryImpl(SongRepository):
    def add(self, song: Song) -> None:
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

    def get(self, song_id: uuid.UUID) -> Song | None:
        row = SongModel.objects.filter(id=song_id).first()
        return None if row is None else to_song_entity(row)

    def update(self, song: Song) -> None:
        SongModel.objects.filter(id=song.id).update(
            provider=song.provider.value,
            external_id=song.external_id,
            url=song.url,
            title=song.title[:300],
            duration_seconds=song.duration_seconds,
        )

    def delete(self, song_id: uuid.UUID) -> None:
        SongModel.objects.filter(id=song_id).delete()

    def find_by_external(
        self, event_id: uuid.UUID, provider: SongProvider, external_id: str
    ) -> Song | None:
        row = SongModel.objects.filter(
            event_id=event_id, provider=provider.value, external_id=external_id
        ).first()
        return None if row is None else to_song_entity(row)

    def list_for_owner(self, event_id: uuid.UUID, owner_id: uuid.UUID) -> list[Song]:
        rows = SongModel.objects.filter(event_id=event_id, owner_id=owner_id)
        return [to_song_entity(row) for row in rows]

    def list_for_event(self, event_id: uuid.UUID) -> list[Song]:
        return [to_song_entity(row) for row in SongModel.objects.filter(event_id=event_id)]

    def list_for_participant(self, participant_id: uuid.UUID) -> list[Song]:
        return [to_song_entity(row) for row in SongModel.objects.filter(owner_id=participant_id)]

    def list_page(self, event_id: uuid.UUID, *, limit: int, offset: int) -> list[Song]:
        rows = SongModel.objects.filter(event_id=event_id)[offset : offset + limit]
        return [to_song_entity(row) for row in rows]

    def count(self, event_id: uuid.UUID) -> int:
        return SongModel.objects.filter(event_id=event_id).count()

    def delete_for_event(self, event_id: uuid.UUID) -> None:
        SongModel.objects.filter(event_id=event_id).delete()
