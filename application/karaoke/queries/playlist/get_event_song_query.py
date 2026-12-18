import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class GetEventSongQuery:
    event_id: uuid.UUID
    song_id: uuid.UUID
