import uuid

import pytest

from application.karaoke.interfaces import (
    ParticipantRepository,
    PasswordHasher,
    TokenIssuer,
    TokenPair,
)
from domain.karaoke.entities import Participant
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
