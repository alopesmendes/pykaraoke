import uuid
from datetime import datetime

from application.karaoke.ports.repositories.verification_code_repository import (
    VerificationCodeRepository,
)
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode


class FakeVerificationCodeRepository(VerificationCodeRepository):
    def __init__(self):
        self.rows: list[VerificationCode] = []

    def add(self, code: VerificationCode) -> None:
        self.rows.append(code)

    def list_for(self, participant_id: uuid.UUID) -> list[VerificationCode]:
        mine = [row for row in self.rows if row.participant_id == participant_id]
        return sorted(mine, key=lambda row: row.sent_at)

    def count_sent_since(self, channel: VerificationChannel, since: datetime) -> int:
        return sum(1 for row in self.rows if row.channel is channel and row.sent_at >= since)
