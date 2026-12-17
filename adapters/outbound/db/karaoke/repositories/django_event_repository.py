import uuid
from collections.abc import Iterable

from adapters.outbound.db.karaoke.mappers.event_mapper import to_event_entity
from adapters.outbound.db.karaoke.models.event_model import EventModel
from application.karaoke.ports.repositories.event_repository import EventRepository
from domain.karaoke.entities.event_entity import Event


class DjangoEventRepository(EventRepository):
    @classmethod
    def delete(cls, event_id: uuid.UUID) -> None:
        EventModel.objects.filter(id=event_id).delete()

    @classmethod
    def lock(cls, event_id: uuid.UUID) -> None:
        # Evaluated to force the row lock. Needs the surrounding transaction.atomic().
        list(EventModel.objects.select_for_update().filter(id=event_id))

    @classmethod
    def add(cls, event: Event) -> None:
        EventModel.objects.create(
            id=event.id,
            title=event.title,
            place=event.place,
            starts_at=event.starts_at,
            capacity=event.capacity,
            signup_deadline=event.signup_deadline,
            duration_minutes=event.duration_minutes,
        )

    @classmethod
    def get(cls, event_id: uuid.UUID) -> Event | None:
        row = EventModel.objects.filter(id=event_id).first()
        return None if row is None else to_event_entity(row)

    @classmethod
    def list_all(cls) -> list[Event]:
        return [to_event_entity(row) for row in EventModel.objects.all()]

    @classmethod
    def get_many(cls, event_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Event]:
        rows = EventModel.objects.filter(id__in=list(event_ids))
        return {row.id: to_event_entity(row) for row in rows}
