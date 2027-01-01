from adapters.inbound.api.karaoke.responses.participation_responses import (
    OwnParticipationResponse,
    ParticipationResponse,
    RosterResponse,
    RosterRowResponse,
)


def to_participation_response(participation) -> ParticipationResponse:
    return ParticipationResponse(
        event_id=participation.event_id,
        intent=participation.intent.value,
        placement=participation.placement.value,
        invites=participation.invites,
        signed_up_at=participation.signed_up_at,
    )


def to_own_participation_response(participation, event) -> OwnParticipationResponse:
    return OwnParticipationResponse(
        event_id=participation.event_id,
        intent=participation.intent.value,
        placement=participation.placement.value,
        invites=participation.invites,
        signed_up_at=participation.signed_up_at,
        place=event.place,
        starts_at=event.starts_at,
    )


def to_roster_response(roster) -> RosterResponse:
    return RosterResponse(
        capacity=roster.capacity,
        seats_taken=roster.seats_taken,
        rows=[
            RosterRowResponse(
                participant_id=row.participant_id,
                pseudo=row.pseudo,
                fullname=row.fullname,
                role=row.role.value,
                intent=row.intent.value,
                placement=row.placement.value,
                invites=row.invites,
                signed_up_at=row.signed_up_at,
            )
            for row in roster.rows
        ],
    )
