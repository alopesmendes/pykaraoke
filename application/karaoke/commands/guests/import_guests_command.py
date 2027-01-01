from dataclasses import dataclass
from datetime import date, datetime

from application.karaoke.commands.guests.guest_import_row import GuestImportRow


@dataclass(frozen=True)
class ImportGuestsCommand:
    event_date: date
    rows: tuple[GuestImportRow, ...]
    now: datetime
