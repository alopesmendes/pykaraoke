"""Who the caller is."""

import uuid
from dataclasses import dataclass

from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound


@dataclass(frozen=True)
class GetProfileQuery:
    """`is_staff` comes from the signed-in user, not from the database."""

    participant_id: uuid.UUID
    is_staff: bool


@dataclass(frozen=True)
class Profile:
    pseudo: str
    fullname: str
    is_staff: bool


class GetProfileUseCase:
    def __init__(self, participants: ParticipantRepository):
        self._participants = participants

    def execute(self, query: GetProfileQuery) -> Profile:
        person = self._participants.get_many([query.participant_id]).get(query.participant_id)
        if person is None:
            raise ParticipantNotFound(str(query.participant_id))
        return Profile(pseudo=person.pseudo, fullname=person.fullname, is_staff=query.is_staff)
