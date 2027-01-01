import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.exceptions.password_reset_exceptions import InvalidPasswordResetToken


@dataclass(frozen=True)
class PasswordResetToken:
    """A one-time reset link. Only the SHA-256 of the link's token is kept, never the token."""

    participant_id: uuid.UUID
    token_hash: str
    created_at: datetime
    used_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.token_hash:
            raise InvalidPasswordResetToken("a reset link needs its hash")
        # tzinfo can be set while the offset is still None, so ask for the offset.
        if self.created_at.utcoffset() is None:
            raise InvalidPasswordResetToken("created_at needs a timezone")
        if self.used_at is None:
            return
        if self.used_at.utcoffset() is None:
            raise InvalidPasswordResetToken("used_at needs a timezone")
        if self.used_at < self.created_at:
            raise InvalidPasswordResetToken("a link cannot be used before it was created")
