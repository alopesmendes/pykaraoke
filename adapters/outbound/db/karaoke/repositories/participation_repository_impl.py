import uuid
from collections.abc import Iterable
from datetime import datetime

from django.db import IntegrityError, transaction
from django.db.models import Count

from adapters.outbound.db.karaoke.mappers.participation_mapper import (
    to_participation_entity,
    to_participation_fields,
)
from adapters.outbound.db.karaoke.models.participation_model import ParticipationModel
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.participation_exceptions import AlreadySignedUp


class ParticipationRepositoryImpl(ParticipationRepository):
    def add(self, participation: Participation) -> None:
        # The unique (event, participant) pair is the only unique rule on this row. A
        # violation here means a concurrent duplicate sign-up.
        try:
            with transaction.atomic():
                ParticipationModel.objects.create(
                    id=participation.id, **to_participation_fields(participation)
                )
        except IntegrityError as exc:
            raise AlreadySignedUp(str(participation.event_id)) from exc

    def delete(self, participation_id: uuid.UUID) -> None:
        ParticipationModel.objects.filter(id=participation_id).delete()

    def delete_for_event(self, event_id: uuid.UUID) -> None:
        ParticipationModel.objects.filter(event_id=event_id).delete()

    def update(self, participation: Participation) -> None:
        ParticipationModel.objects.filter(id=participation.id).update(
            **to_participation_fields(participation)
        )

    def get(self, event_id: uuid.UUID, participant_id: uuid.UUID) -> Participation | None:
        row = ParticipationModel.objects.filter(
            event_id=event_id, participant_id=participant_id
        ).first()
        return None if row is None else to_participation_entity(row)

    def get_by_response_id(self, event_id: uuid.UUID, response_id: str) -> Participation | None:
        row = ParticipationModel.objects.filter(event_id=event_id, response_id=response_id).first()
        return None if row is None else to_participation_entity(row)

    def list_all(self) -> list[Participation]:
        return [to_participation_entity(row) for row in ParticipationModel.objects.all()]

    def list_for_event(self, event_id: uuid.UUID) -> list[Participation]:
        rows = ParticipationModel.objects.filter(event_id=event_id).order_by("signed_up_at")
        return [to_participation_entity(row) for row in rows]

    def list_for_participant(self, participant_id: uuid.UUID) -> list[Participation]:
        rows = ParticipationModel.objects.filter(participant_id=participant_id).order_by(
            "signed_up_at"
        )
        return [to_participation_entity(row) for row in rows]

    def last_before(self, participant_id: uuid.UUID, starts_at: datetime) -> Participation | None:
        row = (
            ParticipationModel.objects.filter(
                participant_id=participant_id, event__starts_at__lt=starts_at
            )
            .order_by("-event__starts_at")
            .first()
        )
        return None if row is None else to_participation_entity(row)

    def count_karaokes(self, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, int]:
        # Same rule as `counts_as_karaoke`. order_by() clears Meta.ordering, which would
        # otherwise join the group by.
        rows = (
            ParticipationModel.objects.filter(
                participant_id__in=list(participant_ids),
                intent=Intent.GOING,
                placement=Placement.ACCEPTED,
            )
            .order_by()
            .values("participant_id")
            .annotate(total=Count("id"))
        )
        return {row["participant_id"]: row["total"] for row in rows}
