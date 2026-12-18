"""A participant changes their intent or invites."""

from dataclasses import replace

from application.karaoke.commands.events.place_waiting_command import PlaceWaitingCommand
from application.karaoke.commands.events.update_participation_command import (
    UpdateParticipationCommand,
)
from application.karaoke.commands.playlist.withdraw_songs_if_not_singing_command import (
    WithdrawSongsIfNotSingingCommand,
)
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from application.karaoke.use_cases.events.place_waiting_use_case import PlaceWaitingUseCase
from application.karaoke.use_cases.playlist.withdraw_songs_if_not_singing_use_case import (
    WithdrawSongsIfNotSingingUseCase,
)
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.ban_exceptions import BannedFromEvent
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound
from domain.karaoke.rules.event_rules import (
    check_invites_fit,
    check_new_invites,
    seats_taken,
)


class UpdateParticipationUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
        songs: SongRepository,
        duets: DuetRequestRepository,
    ):
        self._events = events
        self._participations = participations
        self._bans = bans
        self._withdraw_if_not_singing = WithdrawSongsIfNotSingingUseCase(
            events, participations, songs, duets
        )
        self._get_open_event = GetOpenEventUseCase(events)
        self._place_waiting = PlaceWaitingUseCase(events, participations)

    def execute(self, command: UpdateParticipationCommand) -> Participation:
        event_id, participant_id = command.event_id, command.participant_id
        self._events.lock(event_id)
        event = self._get_open_event.execute(GetOpenEventQuery(event_id=event_id, now=command.now))
        if self._bans.is_banned_from(participant_id, event_id):
            raise BannedFromEvent(str(event_id))
        current = self._participations.get(event_id, participant_id)
        if current is None:
            raise ParticipationNotFound(str(event_id))

        if command.invites is not None:
            check_new_invites(command.invites)
        intent = current.intent if command.intent is None else command.intent
        invites = current.invites if command.invites is None else command.invites
        changed = replace(current, intent=intent, invites=invites)
        if intent is Intent.GOING and current.placement is Placement.ACCEPTED:
            others = [
                p
                for p in self._participations.list_for_event(event_id)
                if p.participant_id != participant_id
            ]
            check_invites_fit(event, others_seats=seats_taken(others), new_invites=invites)

        self._participations.update(changed)
        if command.now >= event.signup_deadline:
            self._place_waiting.execute(PlaceWaitingCommand(event=event))
        updated = self._participations.get(event_id, participant_id)
        if updated is None:
            raise ParticipationNotFound(str(event_id))
        self._withdraw_if_not_singing.execute(
            WithdrawSongsIfNotSingingCommand(
                event_id=event_id, participant_id=participant_id, now=command.now
            )
        )
        return updated
