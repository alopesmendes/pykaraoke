import uuid

from application.karaoke.ports.repositories.password_reset_request_repository import (
    PasswordResetRequestRepository,
)
from domain.karaoke.entities.password_reset_request_entity import PasswordResetRequest


class FakePasswordResetRequestRepository(PasswordResetRequestRepository):
    def __init__(self):
        self._pending: dict[uuid.UUID, PasswordResetRequest] = {}

    def replace_pending(self, request: PasswordResetRequest) -> None:
        self._pending[request.participant_id] = request

    def get_pending(self, participant_id: uuid.UUID) -> PasswordResetRequest | None:
        return self._pending.get(participant_id)

    def list_pending(self) -> list[PasswordResetRequest]:
        return sorted(self._pending.values(), key=lambda request: request.created_at)

    def delete(self, participant_id: uuid.UUID) -> None:
        self._pending.pop(participant_id, None)

    def pending_for(self, participant_id: uuid.UUID) -> PasswordResetRequest | None:
        """Test helper: not on the port. Returns the account's pending request, if any."""
        return self._pending.get(participant_id)

    def count(self) -> int:
        """Test helper: how many accounts have a pending request."""
        return len(self._pending)
