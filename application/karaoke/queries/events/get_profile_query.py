import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class GetProfileQuery:
    """`is_staff` comes from the signed-in user, not from the database."""

    participant_id: uuid.UUID
    is_staff: bool
