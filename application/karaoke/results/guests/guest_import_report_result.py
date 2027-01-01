from dataclasses import dataclass

from application.karaoke.results.guests.guest_import_row_error_result import GuestImportRowError


@dataclass(frozen=True)
class GuestImportReport:
    """Created: a new participation. Updated: an existing one changed.

    Skipped: it was already the same.
    """

    created: int
    updated: int
    skipped: int
    errors: tuple[GuestImportRowError, ...]
