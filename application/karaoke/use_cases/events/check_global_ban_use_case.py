"""Used on every participant request, so a token issued before a ban stops working."""

import uuid
from dataclasses import dataclass

from application.karaoke.ports.repositories.ban_repository import BanRepository


@dataclass(frozen=True)
class CheckGlobalBanQuery:
    participant_id: uuid.UUID


class CheckGlobalBanUseCase:
    def __init__(self, bans: BanRepository):
        self._bans = bans

    def execute(self, query: CheckGlobalBanQuery) -> bool:
        return self._bans.is_globally_banned(query.participant_id)
