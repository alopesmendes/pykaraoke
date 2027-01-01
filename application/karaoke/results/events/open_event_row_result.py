from dataclasses import dataclass

from domain.karaoke.entities.event_entity import Event


@dataclass(frozen=True)
class OpenEventRow:
    """An event that is not over, with the seats its participants take."""

    event: Event
    seats_taken: int
