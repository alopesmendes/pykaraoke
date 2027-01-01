from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState


def to_participant_entity(row: ParticipantModel) -> Participant:
    return Participant(
        id=row.id,
        fullname=row.fullname,
        pseudo=row.pseudo,
        created_at=row.created_at,
        verified_at=row.verified_at,
        role=ParticipantRole(row.role),
        reset_limit=ResetLimitState(
            last_requested_at=row.reset_last_requested_at,
            window_started_at=row.reset_window_started_at,
            count=row.reset_window_count,
        ),
    )
