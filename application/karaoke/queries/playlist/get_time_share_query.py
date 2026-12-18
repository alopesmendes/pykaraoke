from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.event_entity import Event


@dataclass(frozen=True)
class GetTimeShareQuery:
    event: Event
    now: datetime
