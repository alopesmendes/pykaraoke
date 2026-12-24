import uuid
from dataclasses import replace
from datetime import datetime

from application.karaoke.ports.repositories.verification_code_repository import (
    VerificationCodeRepository,
)
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode


class FakeVerificationCodeRepository(VerificationCodeRepository):
    def __init__(self, participants=None):
        self.rows: list[VerificationCode] = []
        self._participants = participants

    def add(self, code: VerificationCode) -> None:
        self.rows.append(code)

    def list_for(self, participant_id: uuid.UUID) -> list[VerificationCode]:
        mine = [row for row in self.rows if row.participant_id == participant_id]
        return sorted(mine, key=lambda row: row.sent_at)

    def count_sent_since(self, channel: VerificationChannel, since: datetime) -> int:
        return sum(1 for row in self.rows if row.channel is channel and row.sent_at >= since)

    def count_try(self, code: VerificationCode, *, limit: int) -> bool:
        for index, row in enumerate(self.rows):
            if row.participant_id == code.participant_id and row.sent_at == code.sent_at:
                if row.failed_tries >= limit:
                    return False
                self.rows[index] = replace(row, failed_tries=row.failed_tries + 1)
                return True
        return False

    def delete_verified_before(self, before: datetime) -> None:
        verified = {
            p.id for p in self._participants.participants.values() if p.verified_at is not None
        }
        self.rows = [
            row
            for row in self.rows
            if not (row.participant_id in verified and row.sent_at < before)
        ]
