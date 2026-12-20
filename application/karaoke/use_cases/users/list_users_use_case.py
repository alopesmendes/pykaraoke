"""Admin reads one page of users, narrowed by status for an event and by a search."""

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_event_query import GetEventQuery
from application.karaoke.queries.users.list_users_query import ListUsersQuery
from application.karaoke.results.users.user_row_result import UserRow
from application.karaoke.results.users.users_page_result import UsersPage
from application.karaoke.use_cases.events.get_event_use_case import GetEventUseCase
from domain.karaoke.rules.user_rules import needs_event


class ListUsersUseCase:
    def __init__(
        self,
        events: EventRepository,
        participants: ParticipantRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
    ):
        self._participants = participants
        self._participations = participations
        self._bans = bans
        self._get_event = GetEventUseCase(events)

    def execute(self, query: ListUsersQuery) -> UsersPage:
        """A fixed number of queries, whatever the page size.

        A status that is about an event, with no event chosen, finds nobody. An event id that
        is not needed (no status, or `globally_banned`) is ignored, not checked.
        """
        status = query.status
        event_id = None
        if status is not None and needs_event(status):
            if query.event_id is None:
                return UsersPage(count=0, page=query.page, page_size=query.page_size, items=[])
            self._get_event.execute(GetEventQuery(event_id=query.event_id))
            event_id = query.event_id

        search = query.search.strip()
        count = self._participants.count(status=status, event_id=event_id, search=search)
        people = self._participants.list_page(
            status=status,
            event_id=event_id,
            search=search,
            limit=query.page_size,
            offset=(query.page - 1) * query.page_size,
        )
        ids = [person.id for person in people]
        karaokes = self._participations.count_karaokes(ids)
        banned = {
            b.participant_id for b in self._bans.list_for_participants(ids) if b.event_id is None
        }
        items = [
            UserRow(
                id=person.id,
                pseudo=person.pseudo,
                fullname=person.fullname,
                created_at=person.created_at,
                karaoke_count=karaokes.get(person.id, 0),
                is_globally_banned=person.id in banned,
            )
            for person in people
        ]
        return UsersPage(count=count, page=query.page, page_size=query.page_size, items=items)
