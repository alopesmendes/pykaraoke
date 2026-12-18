"""Admin reads who signed up to an event."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_event_query import GetEventQuery
from application.karaoke.queries.events.list_event_roster_query import ListEventRosterQuery
from application.karaoke.use_cases.events.get_event_use_case import GetEventUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.rules.event_rules import seats_taken


@dataclass(frozen=True)
class RosterRow:
    participant_id: uuid.UUID
    pseudo: str
    fullname: str
    intent: Intent
    placement: Placement
    invites: int
    signed_up_at: datetime


@dataclass(frozen=True)
class EventRoster:
    event: Event
    rows: list[RosterRow]
    seats_taken: int

    @property
    def capacity(self) -> int:
        return self.event.capacity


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
                intent=p.intent,
                placement=p.placement,
                invites=p.invites,
                signed_up_at=p.signed_up_at,
            )
            for p in rows
            if p.participant_id in people
        ]
        return EventRoster(event=event, rows=roster, seats_taken=seats_taken(rows))
