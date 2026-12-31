from adapters.outbound.db.karaoke.mappers.password_reset_request_mapper import (
    to_password_reset_request_entity,
)
from adapters.outbound.db.karaoke.models.password_reset_request_model import (
    PasswordResetRequestModel,
)
from application.karaoke.ports.repositories.password_reset_request_repository import (
    PasswordResetRequestRepository,
)
from domain.karaoke.entities.password_reset_request_entity import PasswordResetRequest


class PasswordResetRequestRepositoryImpl(PasswordResetRequestRepository):
    def replace_pending(self, request: PasswordResetRequest) -> None:
        # One row per account: the request of this account, if any, is overwritten.
        PasswordResetRequestModel.objects.update_or_create(
            participant_id=request.participant_id,
            defaults={
                "pseudo": request.pseudo,
                "email": request.email,
                "language": request.language,
                "created_at": request.created_at,
            },
        )

    def list_pending(self) -> list[PasswordResetRequest]:
        rows = PasswordResetRequestModel.objects.order_by("created_at")
        return [to_password_reset_request_entity(row) for row in rows]
