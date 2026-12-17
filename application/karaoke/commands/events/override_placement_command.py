import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.participation_entity import Placement


@dataclass(frozen=True)
class OverridePlacementCommand:
    event_id: uuid.UUID
    participant_id: uuid.UUID
    placement: Placement
    now: datetime
