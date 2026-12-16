"""Admin bans a participant."""

import uuid
from dataclasses import dataclass, replace
from datetime import datetime

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.ports.security.token_issuer import TokenIssuer
from application.karaoke.use_cases.events.event_checks import place_waiting, require_event
from application.karaoke.use_cases.playlist.song_withdrawal import withdraw_songs
from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.rules.event_rules import is_closed


@dataclass(frozen=True)
class BanParticipantCommand:
    participant_id: uuid.UUID
    event_id: uuid.UUID | None
    now: datetime


class BanParticipantUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
        issuer: TokenIssuer,
        songs: SongRepository,
        duets: DuetRequestRepository,
    ):
        self._events = events
        self._participations = participations
        self._bans = bans
        self._issuer = issuer
        self._songs = songs
        self._duets = duets

    def execute(self, command: BanParticipantCommand) -> Ban:
        """Ban a participant from every event (event_id None) or from one event.

        The ban removes their seats and songs in the affected upcoming events. A global ban
        also revokes their refresh tokens. The next waiting person is promoted after the
        deadline, as for a not-going.
        """
        participant_id, event_id = command.participant_id, command.event_id
        if event_id is not None:
            require_event(self._events, event_id)
        ban = Ban(participant_id=participant_id, event_id=event_id, created_at=command.now)
        self._bans.add(ban)

        if event_id is None:
            self._issuer.revoke_all(participant_id)
        for event in self._refuse_places(command):
            if command.now >= event.signup_deadline:
                place_waiting(self._events, event, self._participations)
        withdraw_songs(
            self._events,
            self._songs,
            self._duets,
            participant_id=participant_id,
            now=command.now,
            event_id=event_id,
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
            event = self._events.get(row.event_id)
            if event is None or is_closed(event, command.now):
                continue
            refused = replace(row, intent=Intent.NOT_GOING, placement=Placement.REFUSED)
            self._participations.update(refused)
            affected.append(event)
        return affected
