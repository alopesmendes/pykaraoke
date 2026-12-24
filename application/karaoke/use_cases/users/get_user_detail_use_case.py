"""Admin reads one user: who they are, their ban, and every event they are tied to."""

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.users.get_user_detail_query import GetUserDetailQuery
from application.karaoke.results.users.user_detail_result import UserDetail
from application.karaoke.results.users.user_event_entry_result import UserEventEntry
from domain.karaoke.exceptions.participant_exceptions import UserNotFound


class GetUserDetailUseCase:
    def __init__(
        self,
        events: EventRepository,
        participants: ParticipantRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
    ):
        self._events = events
        self._participants = participants
        self._participations = participations
        self._bans = bans

    def execute(self, query: GetUserDetailQuery) -> UserDetail:
        """Events come from sign-ups and from event bans, so a ban without sign-up can be lifted."""
        person = self._participants.get_many([query.participant_id]).get(query.participant_id)
        if person is None:
            raise UserNotFound(str(query.participant_id))

        bans = self._bans.list_for_participants([person.id])
        banned_events = {b.event_id for b in bans if b.event_id is not None}
        signed = {p.event_id: p for p in self._participations.list_for_participant(person.id)}
        known = self._events.get_many([*signed, *banned_events])
        entries = [
            UserEventEntry(
                event_id=event.id,
                title=event.title,
                place=event.place,
                starts_at=event.starts_at,
                intent=signed[event.id].intent if event.id in signed else None,
                placement=signed[event.id].placement if event.id in signed else None,
                invites=signed[event.id].invites if event.id in signed else 0,
                is_banned=event.id in banned_events,
            )
            for event in known.values()
        ]
        entries.sort(key=lambda entry: entry.starts_at, reverse=True)
        return UserDetail(
            id=person.id,
            pseudo=person.pseudo,
            fullname=person.fullname,
            created_at=person.created_at,
            is_staff=self._participants.is_staff(person.id),
            is_globally_banned=any(b.event_id is None for b in bans),
            is_verified=person.verified_at is not None,
            events=entries,
        )
