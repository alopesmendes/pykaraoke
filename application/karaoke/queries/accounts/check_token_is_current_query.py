import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckTokenIsCurrentQuery:
    """The claims a token carries. A claim missing from the token arrives as None."""

    participant_id: uuid.UUID
    role: str | None
    token_version: int | None
