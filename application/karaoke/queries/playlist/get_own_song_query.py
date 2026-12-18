import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class GetOwnSongQuery:
    event_id: uuid.UUID
    song_id: uuid.UUID
    owner_id: uuid.UUID
