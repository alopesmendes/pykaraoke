import uuid
from collections.abc import Iterable

from application.karaoke.ports.repositories.ban_repository import BanRepository
from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.exceptions.ban_exceptions import AlreadyBanned


class FakeBanRepository(BanRepository):
    def __init__(self):
        self.bans: list[Ban] = []

    def add(self, ban: Ban) -> None:
        if any(
            b.participant_id == ban.participant_id and b.event_id == ban.event_id for b in self.bans
        ):
            raise AlreadyBanned(str(ban.participant_id))
        self.bans.append(ban)

    def remove(self, participant_id: uuid.UUID, event_id: uuid.UUID | None) -> bool:
        before = len(self.bans)
        self.bans = [
            b
            for b in self.bans
            if not (b.participant_id == participant_id and b.event_id == event_id)
        ]
        return len(self.bans) < before

    def is_globally_banned(self, participant_id: uuid.UUID) -> bool:
        return any(b.participant_id == participant_id and b.event_id is None for b in self.bans)

    def is_banned_from(self, participant_id: uuid.UUID, event_id: uuid.UUID) -> bool:
        return any(
            b.participant_id == participant_id and b.event_id in (None, event_id) for b in self.bans
        )

    def delete_for_event(self, event_id: uuid.UUID) -> None:
        self.bans = [b for b in self.bans if b.event_id != event_id]

    def list_for_participants(self, participant_ids: Iterable[uuid.UUID]) -> list[Ban]:
        wanted = set(participant_ids)
        return [b for b in self.bans if b.participant_id in wanted]

    def list_all(self) -> list[Ban]:
        return list(self.bans)
