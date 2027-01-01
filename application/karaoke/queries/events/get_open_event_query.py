import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.participant_entity import ParticipantRole


@dataclass(frozen=True)
class GetOpenEventQuery:
    event_id: uuid.UUID
    now: datetime
    # Set when a participant reads the event; a guest may read only the events they are linked to.
    viewer_id: uuid.UUID | None = None
    viewer_role: ParticipantRole | None = None
