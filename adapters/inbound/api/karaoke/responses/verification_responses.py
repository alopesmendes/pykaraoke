from dataclasses import dataclass
from datetime import datetime

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class VerificationStatusResponse(ResponseBody):
    channels: list[str]
    expires_at: datetime | None
    resend_at: datetime | None
    resends_left: int


@dataclass(frozen=True)
class CodeIssuedResponse(ResponseBody):
    expires_at: datetime
    resend_at: datetime
    resends_left: int
