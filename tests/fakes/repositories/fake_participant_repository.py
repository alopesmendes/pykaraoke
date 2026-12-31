import uuid
from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime

from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.exceptions.participant_exceptions import PseudoTaken
from domain.karaoke.rules.user_rules import UserStatusFilter, matches_status


class FakeParticipantRepository(ParticipantRepository):
    """`participations` and `bans` are only needed to filter a user list by status."""

    def __init__(self, participations=None, bans=None):
        self.participants: dict[str, Participant] = {}
        self.hashes: dict[str, str] = {}
        self.admins: set[str] = set()
        self.locked: list[uuid.UUID] = []
        self.token_versions: dict[uuid.UUID, int] = {}
        self._participations = participations
        self._bans = bans

    def lock(self, participant_id: uuid.UUID) -> None:
        self.locked.append(participant_id)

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
        self.participants[key] = replace(self.participants[key], role=ParticipantRole.ADMIN)
        return True

    def revoke_staff(self, pseudo: str) -> bool:
        key = pseudo.lower()
        if key not in self.participants:
            return False
        self.admins.discard(key)
        self.participants[key] = replace(self.participants[key], role=ParticipantRole.PARTICIPANT)
        return True

    def set_password_hash(self, participant_id: uuid.UUID, password_hash: str) -> None:
        for key, person in self.participants.items():
            if person.id == participant_id:
                self.hashes[key] = password_hash
                return

    def save_reset_limit(self, participant_id: uuid.UUID, limit: ResetLimitState) -> None:
        for key, person in self.participants.items():
            if person.id == participant_id:
                self.participants[key] = replace(person, reset_limit=limit)
                return

    def bump_token_version(self, participant_id: uuid.UUID) -> None:
        self.token_versions[participant_id] = self.token_versions.get(participant_id, 0) + 1

    def get_token_state(self, participant_id: uuid.UUID) -> tuple[ParticipantRole, int] | None:
        person = self.get_many([participant_id]).get(participant_id)
        if person is None:
            return None
        return person.role, self.token_versions.get(participant_id, 0)

    def list_page(
        self,
        *,
        status: UserStatusFilter | None,
        event_id: uuid.UUID | None,
        search: str,
        limit: int,
        offset: int,
    ) -> list[Participant]:
        found = self._found(status, event_id, search)
        return found[offset : offset + limit]

    def count(
        self, *, status: UserStatusFilter | None, event_id: uuid.UUID | None, search: str
    ) -> int:
        return len(self._found(status, event_id, search))

    def mark_verified(self, participant_id: uuid.UUID, verified_at: datetime) -> None:
        person = self.get_many([participant_id]).get(participant_id)
        if person is not None and person.verified_at is None:
            self.participants[person.pseudo.lower()] = replace(person, verified_at=verified_at)

    def is_staff(self, participant_id: uuid.UUID) -> bool:
        person = self.get_many([participant_id]).get(participant_id)
        return person is not None and person.pseudo.lower() in self.admins

    def delete(self, participant_id: uuid.UUID) -> None:
        person = self.get_many([participant_id]).get(participant_id)
        if person is not None:
            del self.participants[person.pseudo.lower()]
            self.admins.discard(person.pseudo.lower())

    def _found(
        self, status: UserStatusFilter | None, event_id: uuid.UUID | None, search: str
    ) -> list[Participant]:
        needle = search.lower()
        people = [
            p
            for p in self.participants.values()
            if needle in p.pseudo.lower() or needle in p.fullname.lower()
        ]
        if status is not None:
            people = [p for p in people if self._matches(status, event_id, p)]
        return sorted(people, key=lambda p: (-p.created_at.timestamp(), str(p.id)))

    def _matches(
        self, status: UserStatusFilter, event_id: uuid.UUID | None, p: Participant
    ) -> bool:
        participation = (
            self._participations.get(event_id, p.id)
            if event_id is not None and self._participations
            else None
        )
        return matches_status(
            status,
            participation=participation,
            banned_from_event=event_id is not None and self._bans.is_banned_from(p.id, event_id),
            globally_banned=self._bans.is_globally_banned(p.id),
            verified=p.verified_at is not None,
        )
