import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class GetParticipantHistoryQuery:
    participant_id: uuid.UUID
