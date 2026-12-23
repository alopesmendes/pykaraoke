import uuid
from abc import ABC, abstractmethod
from datetime import datetime

from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode


class VerificationCodeRepository(ABC):
    @abstractmethod
    def add(self, code: VerificationCode) -> None:
        """Save a code. Earlier codes of the same participant stay, so re-sends are counted."""

    @abstractmethod
    def list_for(self, participant_id: uuid.UUID) -> list[VerificationCode]:
        """Return every code of this participant, oldest first."""

    @abstractmethod
    def count_sent_since(self, channel: VerificationChannel, since: datetime) -> int:
        """Count the codes sent on this channel since `since`, for every participant."""

    @abstractmethod
    def count_try(self, code: VerificationCode, *, limit: int) -> bool:
        """Count one try against this code, if it has had fewer than `limit` so far.

        Return False and change nothing when the limit is reached. The check and the count are
        one step, so callers running at the same time share `limit` tries between them.
        """

    @abstractmethod
    def delete_verified_before(self, before: datetime) -> None:
        """Delete the codes sent before `before` that belong to verified accounts."""
