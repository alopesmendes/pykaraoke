import uuid
from collections.abc import Iterable

from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.exceptions.participant_exceptions import PseudoTaken


class FakeParticipantRepository(ParticipantRepository):
    def __init__(self):
        self.participants: dict[str, Participant] = {}
        self.hashes: dict[str, str] = {}
        self.admins: set[str] = set()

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

    def grant_staff(self, pseudo: str) -> bool:
        key = pseudo.lower()
        if key not in self.participants:
            return False
        self.admins.add(key)
        return True
