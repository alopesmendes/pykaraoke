"""Admin bans a participant."""

from dataclasses import replace

from application.karaoke.commands.events.ban_participant_command import BanParticipantCommand
from application.karaoke.commands.events.place_waiting_command import PlaceWaitingCommand
from application.karaoke.commands.playlist.withdraw_songs_command import WithdrawSongsCommand
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.ports.security.token_issuer import TokenIssuer
from application.karaoke.queries.events.get_event_query import GetEventQuery
from application.karaoke.use_cases.events.get_event_use_case import GetEventUseCase
from application.karaoke.use_cases.events.place_waiting_use_case import PlaceWaitingUseCase
from application.karaoke.use_cases.playlist.withdraw_songs_use_case import WithdrawSongsUseCase
from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.ban_exceptions import GuestCannotBeBanned
from domain.karaoke.rules.event_rules import is_closed


class BanParticipantUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
        issuer: TokenIssuer,
        songs: SongRepository,
        duets: DuetRequestRepository,
        participants: ParticipantRepository,
    ):
        self._events = events
        self._participants = participants
        self._participations = participations
        self._bans = bans
        self._issuer = issuer
        self._withdraw_songs = WithdrawSongsUseCase(events, songs, duets)
        self._get_event = GetEventUseCase(events)
        self._place_waiting = PlaceWaitingUseCase(events, participations)

    def execute(self, command: BanParticipantCommand) -> Ban:
        """Ban a participant from every event (event_id None) or from one event.

        The ban removes their seats and songs in the affected upcoming events. A global ban
        also revokes their refresh tokens. The next waiting person is promoted after the
        deadline, as for a not-going.
        """
        participant_id, event_id = command.participant_id, command.event_id
        person = self._participants.get_many([participant_id]).get(participant_id)
        if person is not None and person.role is ParticipantRole.GUEST:
            raise GuestCannotBeBanned()
        if event_id is not None:
            self._get_event.execute(GetEventQuery(event_id=event_id))
        ban = Ban(participant_id=participant_id, event_id=event_id, created_at=command.now)
        self._bans.add(ban)

        if event_id is None:
            self._issuer.revoke_all(participant_id)
        for event in self._refuse_places(command):
            if command.now >= event.signup_deadline:
                self._place_waiting.execute(PlaceWaitingCommand(event=event))
        self._withdraw_songs.execute(
            WithdrawSongsCommand(participant_id=participant_id, now=command.now, event_id=event_id)
        )
        return ban

    def _refuse_places(self, command: BanParticipantCommand) -> list[Event]:
        """Refuse the banned person in open events. Return those events."""
        if command.event_id is None:
            rows = self._participations.list_for_participant(command.participant_id)
        else:
            row = self._participations.get(command.event_id, command.participant_id)
            rows = [] if row is None else [row]

        affected = []
        for row in rows:
            # Lock the event before its participation is written, as a capacity change does.
            self._events.lock(row.event_id)
            event = self._events.get(row.event_id)
            if event is None or is_closed(event, command.now):
                continue
            refused = replace(row, intent=Intent.NOT_GOING, placement=Placement.REFUSED)
            self._participations.update(refused)
            affected.append(event)
        return affected
