from dataclasses import dataclass

from domain.karaoke.entities.participant_entity import ParticipantRole


@dataclass(frozen=True)
class Profile:
    pseudo: str
    fullname: str
    is_staff: bool
    is_verified: bool
    role: ParticipantRole
