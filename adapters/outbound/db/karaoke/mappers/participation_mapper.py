from adapters.outbound.db.karaoke.models.participation_model import ParticipationModel
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement


def to_participation_entity(row: ParticipationModel) -> Participation:
    return Participation(
        id=row.id,
        event_id=row.event_id,
        participant_id=row.participant_id,
        intent=Intent(row.intent),
        placement=Placement(row.placement),
        invites=row.invites,
        signed_up_at=row.signed_up_at,
        response_id=row.response_id,
    )


def to_participation_fields(participation: Participation) -> dict:
    return {
        "event_id": participation.event_id,
        "participant_id": participation.participant_id,
        "intent": participation.intent.value,
        "placement": participation.placement.value,
        "invites": participation.invites,
        "signed_up_at": participation.signed_up_at,
        "response_id": participation.response_id,
    }
