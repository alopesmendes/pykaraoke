import uuid

from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from domain.karaoke.entities.duet_request_entity import DuetRequest


class FakeDuetRequestRepository(DuetRequestRepository):
    def __init__(self):
        self.requests: dict[uuid.UUID, DuetRequest] = {}

    def add(self, request: DuetRequest) -> None:
        self.requests[request.id] = request

    def get(self, request_id):
        return self.requests.get(request_id)

    def update(self, request: DuetRequest) -> None:
        self.requests[request.id] = request

    def list_for_songs(self, song_ids):
        wanted = set(song_ids)
        return [r for r in self.requests.values() if r.song_id in wanted]

    def delete_for_songs(self, song_ids):
        wanted = set(song_ids)
        self.requests = {k: v for k, v in self.requests.items() if v.song_id not in wanted}

    def delete_by_requester(self, requester_id, song_ids):
        wanted = set(song_ids)
        self.requests = {
            k: v
            for k, v in self.requests.items()
            if not (v.requester_id == requester_id and v.song_id in wanted)
        }
