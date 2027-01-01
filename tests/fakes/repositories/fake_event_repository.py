import uuid
from collections.abc import Iterable
from dataclasses import replace

from application.karaoke.ports.repositories.event_repository import EventRepository
from domain.karaoke.entities.event_entity import Event


class FakeEventRepository(EventRepository):
    def __init__(self):
        self.events: dict[uuid.UUID, Event] = {}
        self.locked: list[uuid.UUID] = []

    def lock(self, event_id: uuid.UUID) -> None:
        self.locked.append(event_id)

    def delete(self, event_id: uuid.UUID) -> None:
        self.events.pop(event_id, None)

    def update_capacity(self, event_id: uuid.UUID, capacity: int) -> None:
        self.events[event_id] = replace(self.events[event_id], capacity=capacity)

    def add(self, event: Event) -> None:
        self.events[event.id] = event

    def get(self, event_id: uuid.UUID) -> Event | None:
        return self.events.get(event_id)

    def list_all(self) -> list[Event]:
        return sorted(self.events.values(), key=lambda e: e.starts_at)

    def get_many(self, event_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Event]:
        wanted = set(event_ids)
        return {e.id: e for e in self.events.values() if e.id in wanted}
