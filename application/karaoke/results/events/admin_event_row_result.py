from dataclasses import dataclass

from domain.karaoke.entities.event_entity import Event


@dataclass(frozen=True)
class AdminEventRow:
    event: Event
    is_closed: bool
    seats_taken: int
