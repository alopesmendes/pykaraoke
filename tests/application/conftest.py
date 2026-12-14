import uuid
from collections.abc import Iterable
from datetime import datetime

import pytest

from application.karaoke.interfaces import (
    EventRepository,
    ParticipantRepository,
    ParticipationRepository,
    PasswordHasher,
    TokenIssuer,
    TokenPair,
)
from domain.karaoke.entities import Event, Participant, Participation
from domain.karaoke.exceptions import PseudoTaken


class FakeParticipantRepository(ParticipantRepository):
    def __init__(self):
        self.participants: dict[str, Participant] = {}
        self.hashes: dict[str, str] = {}

    def add_with_password(self, participant: Participant, password_hash: str) -> None:
        key = participant.pseudo.lower()
        if key in self.participants:
            raise PseudoTaken(participant.pseudo)
        self.participants[key] = participant
        self.hashes[key] = password_hash

    def find_by_pseudo(self, pseudo: str) -> tuple[Participant, str] | None:
        key = pseudo.lower()
        if key not in self.participants:
            return None
        return self.participants[key], self.hashes[key]

    def get_many(self, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Participant]:
        wanted = set(participant_ids)
        return {p.id: p for p in self.participants.values() if p.id in wanted}


class FakePasswordHasher(PasswordHasher):
    def __init__(self):
        self.calls: list[str] = []

    def hash(self, password: str) -> str:
        self.calls.append("hash")
        return f"hashed:{password}"

    def verify(self, password: str, password_hash: str) -> bool:
        self.calls.append("verify")
        return password_hash == f"hashed:{password}"


class FakeTokenIssuer(TokenIssuer):
    def __init__(self):
        self.revoked: list[uuid.UUID] = []

    @classmethod
    def issue(cls, participant_id: uuid.UUID) -> TokenPair:
        return TokenPair(
            access_token=f"access_token:{participant_id}",
            refresh_token=f"refresh_token:{participant_id}",
        )

    def revoke_all(self, participant_id: uuid.UUID) -> None:
        self.revoked.append(participant_id)


@pytest.fixture
def participants():
    return FakeParticipantRepository()


@pytest.fixture
def hasher():
    return FakePasswordHasher()


@pytest.fixture
def issuer():
    return FakeTokenIssuer()


class FakeEventRepository(EventRepository):
    def __init__(self):
        self.events: dict[uuid.UUID, Event] = {}
        self.locked: list[uuid.UUID] = []

    def lock(self, event_id: uuid.UUID) -> None:
        self.locked.append(event_id)

    def add(self, event: Event) -> None:
        self.events[event.id] = event

    def get(self, event_id: uuid.UUID) -> Event | None:
        return self.events.get(event_id)

    def list_all(self) -> list[Event]:
        return sorted(self.events.values(), key=lambda e: e.starts_at)

    def get_many(self, event_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Event]:
        wanted = set(event_ids)
        return {e.id: e for e in self.events.values() if e.id in wanted}


class FakeParticipationRepository(ParticipationRepository):
    def __init__(self, events: FakeEventRepository):
        self.events = events
        self.rows: dict[tuple[uuid.UUID, uuid.UUID], Participation] = {}

    def add(self, participation: Participation) -> None:
        self.rows[(participation.event_id, participation.participant_id)] = participation

    def update(self, participation: Participation) -> None:
        self.rows[(participation.event_id, participation.participant_id)] = participation

    def get(self, event_id: uuid.UUID, participant_id: uuid.UUID) -> Participation | None:
        return self.rows.get((event_id, participant_id))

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


@pytest.fixture
def events():
    return FakeEventRepository()


@pytest.fixture
def participations(events):
    return FakeParticipationRepository(events)
