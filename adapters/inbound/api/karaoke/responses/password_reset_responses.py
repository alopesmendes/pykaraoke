import uuid
from dataclasses import dataclass
from datetime import datetime

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class PendingResetRequestResponse(ResponseBody):
    participant_id: uuid.UUID
    pseudo: str
    fullname: str
    email: str
    created_at: datetime
