from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole


def to_participant_entity(row: ParticipantModel) -> Participant:
    return Participant(
        id=row.id,
        fullname=row.fullname,
        pseudo=row.pseudo,
        created_at=row.created_at,
        verified_at=row.verified_at,
        role=ParticipantRole(row.role),
    )
