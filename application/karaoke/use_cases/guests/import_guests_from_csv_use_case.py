"""Admin imports the sign-up sheet of one evening: its guests, its event and their participations.

Each row is checked on its own. A bad row is reported and the others still go in. A guest is
matched by pseudo among guests only, and a participation by its response id, so a re-import of
the same sheet creates nothing twice.
"""

import uuid
from dataclasses import replace

from application.karaoke.commands.events.create_event_command import CreateEventCommand
from application.karaoke.commands.guests.guest_import_row import GuestImportRow
from application.karaoke.commands.guests.import_guests_command import ImportGuestsCommand
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.results.guests.guest_import_report_result import GuestImportReport
from application.karaoke.results.guests.guest_import_row_error_result import GuestImportRowError
from application.karaoke.use_cases.events.create_event_use_case import CreateEventUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.entities.participation_entity import Participation, Placement
from domain.karaoke.exceptions.guest_exceptions import InvalidGuestRow
from domain.karaoke.rules.event_rules import has_room, is_on_day, seats_taken, starts_at_on
from domain.karaoke.rules.guest_rules import (
    check_guest_fullname,
    check_guest_pseudo,
    check_response_id,
    parse_guest_invites,
    placement_for_status,
)

CREATED = "created"
UPDATED = "updated"
SKIPPED = "skipped"


class ImportGuestsFromCsvUseCase:
    def __init__(
        self,
        events: EventRepository,
        participants: ParticipantRepository,
        participations: ParticipationRepository,
    ):
        self._events = events
        self._participants = participants
        self._participations = participations
        self._create_event = CreateEventUseCase(events)

    def execute(self, command: ImportGuestsCommand) -> GuestImportReport:
        event = self._event_on(command)
        counts = {CREATED: 0, UPDATED: 0, SKIPPED: 0}
        errors: list[GuestImportRowError] = []
        for row in command.rows:
            try:
                counts[self._import_row(event, row, command)] += 1
            except InvalidGuestRow as exc:
                errors.append(GuestImportRowError(line=row.line, code=exc.code))
        if command.replace:
            self._remove_guests_not_in_the_sheet(event, command)
        return GuestImportReport(
            created=counts[CREATED],
            updated=counts[UPDATED],
            skipped=counts[SKIPPED],
            errors=tuple(errors),
        )

    def _event_on(self, command: ImportGuestsCommand) -> Event:
        """The event of the chosen day. It is created when no event starts that day."""
        for event in self._events.list_all():
            if is_on_day(event, command.event_date):
                return event
        return self._create_event.execute(
            CreateEventCommand(now=command.now, starts_at=starts_at_on(command.event_date))
        )

    def _remove_guests_not_in_the_sheet(self, event: Event, command: ImportGuestsCommand) -> None:
        """Remove this evening's guests whose form response is no longer in the pushed rows.

        Only guest participations are looked at, so a site sign-up keeps its place. A guest left
        with no evening is deleted, as the deletion of finished guests does.
        """
        wanted = {row.response_id.strip() for row in command.rows}
        participations = self._participations.list_for_event(event.id)
        people = self._participants.get_many(p.participant_id for p in participations)
        for participation in participations:
            guest = people.get(participation.participant_id)
            if guest is None or guest.role is not ParticipantRole.GUEST:
                continue
            if participation.response_id in wanted:
                continue
            self._participations.delete(participation.id)
            if not self._participations.list_for_participant(guest.id):
                self._participants.delete(guest.id)

    def _placement_with_room(
        self, event: Event, placement: Placement, invites: int, existing: Participation | None
    ) -> Placement:
        """A confirmed guest takes a seat if one is left, else goes to the waiting list.

        The seats of this row's own participation are not counted against it, so a re-import of
        the same sheet does not push a guest out of a seat they already hold.
        """
        if placement is not Placement.ACCEPTED:
            return placement
        others = [
            p
            for p in self._participations.list_for_event(event.id)
            if existing is None or p.id != existing.id
        ]
        if has_room(event, others_seats=seats_taken(others), new_invites=invites):
            return Placement.ACCEPTED
        return Placement.WAITING

    def _import_row(self, event: Event, row: GuestImportRow, command: ImportGuestsCommand) -> str:
        pseudo = check_guest_pseudo(row.pseudo)
        fullname = check_guest_fullname(row.fullname)
        intent, placement = placement_for_status(row.status)
        invites = parse_guest_invites(row.invites)
        response_id = check_response_id(row.response_id)

        existing = self._participations.get_by_response_id(event.id, response_id)
        placement = self._placement_with_room(event, placement, invites, existing)
        guest = self._participants.find_guest_by_pseudo(pseudo)
        if guest is not None:
            # One participation per guest and event: another row of the same guest is refused.
            clash = self._participations.get(event.id, guest.id)
            if clash is not None and (existing is None or clash.id != existing.id):
                raise InvalidGuestRow("already_signed_up")
        else:
            guest = Participant(
                id=uuid.uuid4(),
                fullname=fullname,
                pseudo=pseudo,
                created_at=command.now,
                # The admin's import vouches for the guest, so the guest needs no verification.
                verified_at=command.now,
                role=ParticipantRole.GUEST,
            )
            self._participants.add_guest(guest)

        if existing is None:
            self._participations.add(
                Participation(
                    id=uuid.uuid4(),
                    event_id=event.id,
                    participant_id=guest.id,
                    intent=intent,
                    placement=placement,
                    invites=invites,
                    signed_up_at=command.now,
                    response_id=response_id,
                )
            )
            return CREATED
        wanted = replace(
            existing,
            participant_id=guest.id,
            intent=intent,
            placement=placement,
            invites=invites,
        )
        if wanted == existing:
            return SKIPPED
        self._participations.update(wanted)
        return UPDATED
