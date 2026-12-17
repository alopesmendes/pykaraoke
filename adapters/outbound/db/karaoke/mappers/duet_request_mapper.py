from adapters.outbound.db.karaoke.models.duet_request_model import DuetRequestModel
from domain.karaoke.entities.duet_request_entity import DuetRequest, DuetStatus


def to_duet_request_entity(row: DuetRequestModel) -> DuetRequest:
    return DuetRequest(
        id=row.id,
        song_id=row.song_id,
        requester_id=row.requester_id,
        status=DuetStatus(row.status),
        created_at=row.created_at,
    )
