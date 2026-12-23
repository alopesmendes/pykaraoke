import uuid
from datetime import datetime

from django.db.models import F

from adapters.outbound.db.karaoke.mappers.verification_code_mapper import (
    to_verification_code_entity,
)
from adapters.outbound.db.karaoke.models.verification_code_model import VerificationCodeModel
from application.karaoke.ports.repositories.verification_code_repository import (
    VerificationCodeRepository,
)
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode


class VerificationCodeRepositoryImpl(VerificationCodeRepository):
    def add(self, code: VerificationCode) -> None:
        VerificationCodeModel.objects.create(
            participant_id=code.participant_id,
            channel=code.channel,
            code_hash=code.code_hash,
            sent_at=code.sent_at,
            failed_tries=code.failed_tries,
        )

    def list_for(self, participant_id: uuid.UUID) -> list[VerificationCode]:
        rows = VerificationCodeModel.objects.filter(participant_id=participant_id).order_by(
            "sent_at", "id"
        )
        return [to_verification_code_entity(row) for row in rows]

    def count_sent_since(self, channel: VerificationChannel, since: datetime) -> int:
        return VerificationCodeModel.objects.filter(channel=channel, sent_at__gte=since).count()

    def count_try(self, code: VerificationCode, *, limit: int) -> bool:
        # One UPDATE does the check and the count together, so the database lets only
        # `limit` callers through, however many arrive at once. A code is found by its
        # participant and its sending time: two codes of one person are at least 60 s apart.
        changed = VerificationCodeModel.objects.filter(
            participant_id=code.participant_id,
            sent_at=code.sent_at,
            failed_tries__lt=limit,
        ).update(failed_tries=F("failed_tries") + 1)
        return changed == 1

    def delete_verified_before(self, before: datetime) -> None:
        VerificationCodeModel.objects.filter(
            sent_at__lt=before, participant__verified_at__isnull=False
        ).delete()
