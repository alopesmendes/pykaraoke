import uuid
from collections.abc import Iterable

from django.db import IntegrityError, transaction

from adapters.outbound.db.karaoke.models.duet_request_model import DuetRequestModel
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from domain.karaoke.entities.duet_request_entity import DuetRequest, DuetStatus
from domain.karaoke.exceptions.duet_request_exceptions import DuetAlreadyRequested


def _duet_to_entity(row: DuetRequestModel) -> DuetRequest:
    return DuetRequest(
        id=row.id,
        song_id=row.song_id,
        requester_id=row.requester_id,
        status=DuetStatus(row.status),
        created_at=row.created_at,
    )


class DjangoDuetRequestRepository(DuetRequestRepository):
    @classmethod
    def add(cls, request: DuetRequest) -> None:
        try:
            with transaction.atomic():
                DuetRequestModel.objects.create(
                    id=request.id,
                    song_id=request.song_id,
                    requester_id=request.requester_id,
                    status=request.status.value,
                    created_at=request.created_at,
                )
        except IntegrityError as exc:
            already = DuetRequestModel.objects.filter(
                song_id=request.song_id, requester_id=request.requester_id
            ).exists()
            if not already:
                raise
            raise DuetAlreadyRequested(str(request.song_id)) from exc

    @classmethod
    def get(cls, request_id: uuid.UUID) -> DuetRequest | None:
        row = DuetRequestModel.objects.filter(id=request_id).first()
        return None if row is None else _duet_to_entity(row)

    @classmethod
    def update(cls, request: DuetRequest) -> None:
        DuetRequestModel.objects.filter(id=request.id).update(status=request.status.value)

    @classmethod
    def list_for_songs(cls, song_ids: Iterable[uuid.UUID]) -> list[DuetRequest]:
        rows = DuetRequestModel.objects.filter(song_id__in=list(song_ids))
        return [_duet_to_entity(row) for row in rows]

    @classmethod
    def delete_for_songs(cls, song_ids: Iterable[uuid.UUID]) -> None:
        DuetRequestModel.objects.filter(song_id__in=list(song_ids)).delete()

    @classmethod
    def delete_by_requester(cls, requester_id: uuid.UUID, song_ids: Iterable[uuid.UUID]) -> None:
        DuetRequestModel.objects.filter(
            requester_id=requester_id, song_id__in=list(song_ids)
        ).delete()
