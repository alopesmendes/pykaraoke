import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.exceptions.participant_exceptions import InvalidValidationCode

# The most tries one code allows. The use case and the repository count against it.
MAX_FAILED_TRIES = 5


@dataclass(frozen=True)
class VerificationCode:
    participant_id: uuid.UUID
    channel: VerificationChannel
    code_hash: str
    sent_at: datetime
    failed_tries: int = 0

    def __post_init__(self) -> None:
        if not self.code_hash:
            raise InvalidValidationCode("a code needs its hash")
        if self.failed_tries < 0:
            raise InvalidValidationCode("failed tries cannot be negative")
        if self.failed_tries > MAX_FAILED_TRIES:
            raise InvalidValidationCode("Invalid failed tries")
        # tzinfo can be set while the offset is still None, so ask for the offset.
        if self.sent_at.utcoffset() is None:
            raise InvalidValidationCode("sent_at needs a timezone")
