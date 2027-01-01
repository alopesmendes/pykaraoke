import uuid
from collections.abc import Iterable
from datetime import datetime

from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from domain.karaoke.entities.participation_entity import Participation
from domain.karaoke.rules.user_rules import counts_as_karaoke
from tests.fakes.repositories.fake_event_repository import FakeEventRepository


class FakeParticipationRepository(ParticipationRepository):
    def __init__(self, events: FakeEventRepository):
        self.events = events
        self.rows: dict[tuple[uuid.UUID, uuid.UUID], Participation] = {}

    def add(self, participation: Participation) -> None:
        self.rows[(participation.event_id, participation.participant_id)] = participation

    def update(self, participation: Participation) -> None:
        self.rows[(participation.event_id, participation.participant_id)] = participation

    def delete(self, participation_id: uuid.UUID) -> None:
        self.rows = {k: v for k, v in self.rows.items() if v.id != participation_id}

    def delete_for_event(self, event_id: uuid.UUID) -> None:
        self.rows = {k: v for k, v in self.rows.items() if k[0] != event_id}

    def get(self, event_id: uuid.UUID, participant_id: uuid.UUID) -> Participation | None:
        return self.rows.get((event_id, participant_id))

    def get_by_response_id(self, event_id: uuid.UUID, response_id: str) -> Participation | None:
        for row in self.rows.values():
            if row.event_id == event_id and row.response_id == response_id:
                return row
        return None

    def list_all(self) -> list[Participation]:
        return list(self.rows.values())

    def list_for_event(self, event_id: uuid.UUID) -> list[Participation]:
        rows = [p for p in self.rows.values() if p.event_id == event_id]
        return sorted(rows, key=lambda p: p.signed_up_at)

    def list_for_participant(self, participant_id: uuid.UUID) -> list[Participation]:
        rows = [p for p in self.rows.values() if p.participant_id == participant_id]
        return sorted(rows, key=lambda p: p.signed_up_at)

    def last_before(self, participant_id: uuid.UUID, starts_at: datetime) -> Participation | None:
        earlier = [
            (self.events.events[p.event_id].starts_at, p)
            for p in self.list_for_participant(participant_id)
            if self.events.events[p.event_id].starts_at < starts_at
        ]
        if not earlier:
            return None
        return max(earlier, key=lambda pair: pair[0])[1]

    def count_karaokes(self, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, int]:
        wanted = set(participant_ids)
        counts: dict[uuid.UUID, int] = {}
        for p in self.rows.values():
            if p.participant_id in wanted and counts_as_karaoke(p):
                counts[p.participant_id] = counts.get(p.participant_id, 0) + 1
        return counts
