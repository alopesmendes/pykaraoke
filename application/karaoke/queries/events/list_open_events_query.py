import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.participant_entity import ParticipantRole


@dataclass(frozen=True)
class ListOpenEventsQuery:
    now: datetime
    # The signed-in viewer. A guest only sees the events they are linked to.
    viewer_id: uuid.UUID | None = None
    viewer_role: ParticipantRole | None = None
