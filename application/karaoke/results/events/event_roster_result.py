from dataclasses import dataclass

from application.karaoke.results.events.roster_row_result import RosterRow
from domain.karaoke.entities.event_entity import Event


@dataclass(frozen=True)
class EventRoster:
    event: Event
    rows: list[RosterRow]
    seats_taken: int

    @property
    def capacity(self) -> int:
        return self.event.capacity
