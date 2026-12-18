from dataclasses import dataclass

from domain.karaoke.entities.duet_request_entity import DuetRequest


@dataclass(frozen=True)
class DuetInboxItem:
    request: DuetRequest
    song_title: str
    requester_pseudo: str
