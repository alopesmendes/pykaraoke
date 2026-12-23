from adapters.outbound.db.karaoke.models.verification_code_model import VerificationCodeModel
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode


def to_verification_code_entity(row: VerificationCodeModel) -> VerificationCode:
    return VerificationCode(
        participant_id=row.participant_id,
        channel=VerificationChannel(row.channel),
        code_hash=row.code_hash,
        sent_at=row.sent_at,
        failed_tries=row.failed_tries,
    )
