"""A participant signs up to an event."""

import uuid

from application.karaoke.commands.events.sign_up_to_event_command import SignUpToEventCommand
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.ban_exceptions import BannedFromEvent
from domain.karaoke.exceptions.participation_exceptions import AlreadySignedUp
from domain.karaoke.rules.event_rules import check_invites_non_negative, has_room, seats_taken


class SignUpToEventUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
    ):
        self._events = events
        self._participations = participations
        self._bans = bans
        self._get_open_event = GetOpenEventUseCase(events)

    def execute(self, command: SignUpToEventCommand) -> Participation:
        event_id = command.event_id
        self._events.lock(event_id)
        event = self._get_open_event.execute(GetOpenEventQuery(event_id=event_id, now=command.now))
        if self._bans.is_banned_from(command.participant_id, event_id):
            raise BannedFromEvent(str(event_id))
        if self._participations.get(event_id, command.participant_id) is not None:
            raise AlreadySignedUp(str(event_id))
        check_invites_non_negative(command.invites)

        participation = Participation(
            id=uuid.uuid4(),
            event_id=event_id,
            participant_id=command.participant_id,
            intent=Intent.GOING,
            placement=self._placement(event, command),
            invites=command.invites,
            signed_up_at=command.now,
        )
        self._participations.add(participation)
        return participation

    def _placement(self, event: Event, command: SignUpToEventCommand) -> Placement:
        # Before the deadline, PlaceDueEventsUseCase places everyone in priority order.
        if command.now < event.signup_deadline:
            return Placement.WAITING
        taken = seats_taken(self._participations.list_for_event(event.id))
        fits = has_room(event, others_seats=taken, new_invites=command.invites)
        return Placement.ACCEPTED if fits else Placement.WAITING
