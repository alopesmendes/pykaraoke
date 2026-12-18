import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class RemovePlaylistCommand:
    event_id: uuid.UUID
