"""Wiring of the guest use cases: the sheet import and the cleanup of finished guests."""

from django.db import transaction

from application.karaoke.commands.guests.delete_finished_guests_command import (
    DeleteFinishedGuestsCommand,
)
from application.karaoke.commands.guests.import_guests_command import ImportGuestsCommand
from application.karaoke.results.guests.guest_import_report_result import GuestImportReport
from application.karaoke.use_cases.guests.delete_finished_guests_use_case import (
    DeleteFinishedGuestsUseCase,
)
from application.karaoke.use_cases.guests.import_guests_from_csv_use_case import (
    ImportGuestsFromCsvUseCase,
)
from pykaraoke.composition.adapter_factories import (
    event_repository,
    participant_repository,
    participation_repository,
)


@transaction.atomic
def import_guests_from_csv(command: ImportGuestsCommand) -> GuestImportReport:
    return ImportGuestsFromCsvUseCase(
        event_repository(), participant_repository(), participation_repository()
    ).execute(command)


@transaction.atomic
def delete_finished_guests(command: DeleteFinishedGuestsCommand) -> int:
    return DeleteFinishedGuestsUseCase(
        event_repository(), participant_repository(), participation_repository()
    ).execute(command)
