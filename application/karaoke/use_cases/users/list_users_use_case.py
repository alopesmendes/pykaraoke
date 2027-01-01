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
from domain.karaoke.rules.user_rules import event_status, needs_event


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

        A status that is about an event, with no event chosen, finds nobody. A chosen event
        is always checked, and every row then says where that user stands in it.
        """
        status = query.status
        if status is not None and needs_event(status) and query.event_id is None:
            return UsersPage(count=0, page=query.page, page_size=query.page_size, items=[])
        event_id = query.event_id
        if event_id is not None:
            self._get_event.execute(GetEventQuery(event_id=event_id))
        # Only a status about an event narrows the list by it.
        filter_event_id = event_id if status is not None and needs_event(status) else None

        search = query.search.strip()
        role = query.role
        count = self._participants.count(
            status=status, event_id=filter_event_id, search=search, role=role
        )
        people = self._participants.list_page(
            status=status,
            event_id=filter_event_id,
            search=search,
            role=role,
            limit=query.page_size,
            offset=(query.page - 1) * query.page_size,
        )
        ids = [person.id for person in people]
        karaokes = self._participations.count_karaokes(ids)
        bans = self._bans.list_for_participants(ids)
        banned_globally = {b.participant_id for b in bans if b.event_id is None}
        banned_here = {b.participant_id for b in bans if b.event_id in (None, event_id)}
        seats = {}
        if event_id is not None:
            on_page = set(ids)
            seats = {
                p.participant_id: p
                for p in self._participations.list_for_event(event_id)
                if p.participant_id in on_page
            }
        items = [
            UserRow(
                id=person.id,
                pseudo=person.pseudo,
                fullname=person.fullname,
                created_at=person.created_at,
                karaoke_count=karaokes.get(person.id, 0),
                is_globally_banned=person.id in banned_globally,
                is_verified=person.verified_at is not None,
                role=person.role,
                event_status=None
                if event_id is None
                else event_status(
                    participation=seats.get(person.id),
                    banned_from_event=person.id in banned_here,
                ),
            )
            for person in people
        ]
        return UsersPage(count=count, page=query.page, page_size=query.page_size, items=items)
