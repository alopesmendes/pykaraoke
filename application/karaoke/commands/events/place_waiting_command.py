from dataclasses import dataclass

from domain.karaoke.entities.event_entity import Event


@dataclass(frozen=True)
class PlaceWaitingCommand:
    event: Event
