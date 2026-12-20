import uuid
from collections.abc import Iterable

from django.db import IntegrityError, transaction
from django.db.models import Q

from adapters.outbound.db.karaoke.models.ban_model import BanModel
from application.karaoke.ports.repositories.ban_repository import BanRepository
from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.exceptions.ban_exceptions import AlreadyBanned


class BanRepositoryImpl(BanRepository):
    def add(self, ban: Ban) -> None:
        try:
            with transaction.atomic():
                BanModel.objects.create(
                    participant_id=ban.participant_id,
                    event_id=ban.event_id,
                    created_at=ban.created_at,
                )
        except IntegrityError as exc:
            # The two conditional unique rules are the only ones on this row.
            raise AlreadyBanned(str(ban.participant_id)) from exc

    def remove(self, participant_id: uuid.UUID, event_id: uuid.UUID | None) -> bool:
        deleted, _ = BanModel.objects.filter(
            participant_id=participant_id, event_id=event_id
        ).delete()
        return deleted > 0

    def is_globally_banned(self, participant_id: uuid.UUID) -> bool:
        return BanModel.objects.filter(participant_id=participant_id, event__isnull=True).exists()

    def is_banned_from(self, participant_id: uuid.UUID, event_id: uuid.UUID) -> bool:
        return BanModel.objects.filter(
            Q(event__isnull=True) | Q(event_id=event_id),
            participant_id=participant_id,
        ).exists()

    def delete_for_event(self, event_id: uuid.UUID) -> None:
        BanModel.objects.filter(event_id=event_id).delete()

    def list_for_participants(self, participant_ids: Iterable[uuid.UUID]) -> list[Ban]:
        rows = BanModel.objects.filter(participant_id__in=list(participant_ids))
        return [
            Ban(participant_id=row.participant_id, event_id=row.event_id, created_at=row.created_at)
            for row in rows
        ]

    def list_all(self) -> list[Ban]:
        return [
            Ban(participant_id=row.participant_id, event_id=row.event_id, created_at=row.created_at)
            for row in BanModel.objects.all()
        ]
