import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.exceptions.password_reset_exceptions import InvalidPasswordResetRequest

# The languages the site writes in. The reset email is sent in the one the person used.
SUPPORTED_LANGUAGES = ("fr", "ja")


@dataclass(frozen=True)
class PasswordResetRequest:
    """A pending request, shown to the admin. Deleted when the admin accepts or refuses it."""

    participant_id: uuid.UUID
    pseudo: str
    email: str
    language: str
    created_at: datetime

    def __post_init__(self) -> None:
        if not self.pseudo:
            raise InvalidPasswordResetRequest("a request needs its pseudo")
        if not self.email:
            raise InvalidPasswordResetRequest("a request needs its email")
        if self.language not in SUPPORTED_LANGUAGES:
            raise InvalidPasswordResetRequest("the language is not one the site writes in")
        # tzinfo can be set while the offset is still None, so ask for the offset.
        if self.created_at.utcoffset() is None:
            raise InvalidPasswordResetRequest("created_at needs a timezone")
