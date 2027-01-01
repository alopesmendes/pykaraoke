"""Admin reads who signed up to an event."""

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_event_query import GetEventQuery
from application.karaoke.queries.events.list_event_roster_query import ListEventRosterQuery
from application.karaoke.results.events.event_roster_result import EventRoster
from application.karaoke.results.events.roster_row_result import RosterRow
from application.karaoke.use_cases.events.get_event_use_case import GetEventUseCase
from domain.karaoke.rules.event_rules import seats_taken


class ListEventRosterUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        participants: ParticipantRepository,
    ):
        self._participations = participations
        self._participants = participants
        self._get_event = GetEventUseCase(events)

    def execute(self, query: ListEventRosterQuery) -> EventRoster:
        event = self._get_event.execute(GetEventQuery(event_id=query.event_id))
        rows = self._participations.list_for_event(query.event_id)
        people = self._participants.get_many(p.participant_id for p in rows)
        roster = [
            RosterRow(
                participant_id=p.participant_id,
                pseudo=people[p.participant_id].pseudo,
                fullname=people[p.participant_id].fullname,
                role=people[p.participant_id].role,
                intent=p.intent,
                placement=p.placement,
                invites=p.invites,
                signed_up_at=p.signed_up_at,
            )
            for p in rows
            if p.participant_id in people
        ]
        return EventRoster(event=event, rows=roster, seats_taken=seats_taken(rows))
