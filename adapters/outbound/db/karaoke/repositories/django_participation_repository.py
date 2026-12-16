import uuid
from datetime import datetime

from django.db import IntegrityError, transaction

from adapters.outbound.db.karaoke.models.participation_model import ParticipationModel
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.participation_exceptions import AlreadySignedUp


def _participation_to_entity(row: ParticipationModel) -> Participation:
    return Participation(
        id=row.id,
        event_id=row.event_id,
        participant_id=row.participant_id,
        intent=Intent(row.intent),
        placement=Placement(row.placement),
        invites=row.invites,
        signed_up_at=row.signed_up_at,
    )


def _participation_fields(participation: Participation) -> dict:
    return {
        "event_id": participation.event_id,
        "participant_id": participation.participant_id,
        "intent": participation.intent.value,
        "placement": participation.placement.value,
        "invites": participation.invites,
        "signed_up_at": participation.signed_up_at,
    }


class DjangoParticipationRepository(ParticipationRepository):
    @classmethod
    def add(cls, participation: Participation) -> None:
        # The unique (event, participant) pair is the only unique rule on this row. A
        # violation here means a concurrent duplicate sign-up.
        try:
            with transaction.atomic():
                ParticipationModel.objects.create(
                    id=participation.id, **_participation_fields(participation)
                )
        except IntegrityError as exc:
            raise AlreadySignedUp(str(participation.event_id)) from exc

    @classmethod
    def delete_for_event(cls, event_id: uuid.UUID) -> None:
        ParticipationModel.objects.filter(event_id=event_id).delete()

    @classmethod
    def update(cls, participation: Participation) -> None:
        ParticipationModel.objects.filter(id=participation.id).update(
            **_participation_fields(participation)
        )

    @classmethod
    def get(cls, event_id: uuid.UUID, participant_id: uuid.UUID) -> Participation | None:
        row = ParticipationModel.objects.filter(
            event_id=event_id, participant_id=participant_id
        ).first()
        return None if row is None else _participation_to_entity(row)

    @classmethod
    def list_all(cls) -> list[Participation]:
        return [_participation_to_entity(row) for row in ParticipationModel.objects.all()]

    @classmethod
    def list_for_event(cls, event_id: uuid.UUID) -> list[Participation]:
        rows = ParticipationModel.objects.filter(event_id=event_id).order_by("signed_up_at")
        return [_participation_to_entity(row) for row in rows]

    @classmethod
    def list_for_participant(cls, participant_id: uuid.UUID) -> list[Participation]:
        rows = ParticipationModel.objects.filter(participant_id=participant_id).order_by(
            "signed_up_at"
        )
        return [_participation_to_entity(row) for row in rows]

    @classmethod
    def last_before(cls, participant_id: uuid.UUID, starts_at: datetime) -> Participation | None:
        row = (
            ParticipationModel.objects.filter(
                participant_id=participant_id, event__starts_at__lt=starts_at
            )
            .order_by("-event__starts_at")
            .first()
        )
        return None if row is None else _participation_to_entity(row)
