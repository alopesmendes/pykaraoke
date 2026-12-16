"""A participant changes their intent or invites."""

import uuid
from dataclasses import dataclass, replace
from datetime import datetime

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.events.event_checks import place_waiting, require_open_event
from application.karaoke.use_cases.playlist.song_withdrawal import withdraw_if_not_singing
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.ban_exceptions import BannedFromEvent
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound
from domain.karaoke.rules.event_rules import (
    check_invites_fit,
    check_invites_non_negative,
    seats_taken,
)


@dataclass(frozen=True)
class UpdateParticipationCommand:
    event_id: uuid.UUID
    participant_id: uuid.UUID
    now: datetime
    intent: Intent | None = None
    invites: int | None = None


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
        self._songs = songs
        self._duets = duets

    def execute(self, command: UpdateParticipationCommand) -> Participation:
        event_id, participant_id = command.event_id, command.participant_id
        self._events.lock(event_id)
        event = require_open_event(self._events, event_id, command.now)
        if self._bans.is_banned_from(participant_id, event_id):
            raise BannedFromEvent(str(event_id))
        current = self._participations.get(event_id, participant_id)
        if current is None:
            raise ParticipationNotFound(str(event_id))

        intent = current.intent if command.intent is None else command.intent
        invites = current.invites if command.invites is None else command.invites
        check_invites_non_negative(invites)
        if intent is Intent.GOING and current.placement is Placement.ACCEPTED:
            others = [
                p
                for p in self._participations.list_for_event(event_id)
                if p.participant_id != participant_id
            ]
            check_invites_fit(event, others_seats=seats_taken(others), new_invites=invites)

        self._participations.update(replace(current, intent=intent, invites=invites))
        if command.now >= event.signup_deadline:
            place_waiting(self._events, event, self._participations)
        updated = self._participations.get(event_id, participant_id)
        if updated is None:
            raise ParticipationNotFound(str(event_id))
        withdraw_if_not_singing(
            self._events,
            self._participations,
            self._songs,
            self._duets,
            event_id=event_id,
            participant_id=participant_id,
            now=command.now,
        )
        return updated
