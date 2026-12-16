import uuid
from dataclasses import dataclass

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class BanResponse(ResponseBody):
    participant_id: uuid.UUID
    event_id: uuid.UUID | None
