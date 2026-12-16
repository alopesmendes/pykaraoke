import uuid
from dataclasses import dataclass

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class TokenPairResponse(ResponseBody):
    access_token: str
    refresh_token: str


@dataclass(frozen=True)
class SignUpResponse(ResponseBody):
    participant_id: uuid.UUID
    pseudo: str
    access_token: str
    refresh_token: str
