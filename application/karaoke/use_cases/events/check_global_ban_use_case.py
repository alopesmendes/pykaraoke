"""Used on every participant request, so a token issued before a ban stops working."""

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.queries.events.check_global_ban_query import CheckGlobalBanQuery


class CheckGlobalBanUseCase:
    def __init__(self, bans: BanRepository):
        self._bans = bans

    def execute(self, query: CheckGlobalBanQuery) -> bool:
        return self._bans.is_globally_banned(query.participant_id)
