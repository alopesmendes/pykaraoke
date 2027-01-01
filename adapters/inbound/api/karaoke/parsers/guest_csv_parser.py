"""Read the CSV export of the sign-up sheet into import rows.

It reads only: the rules are in the use case."""

import csv
import io

from application.karaoke.commands.guests.guest_import_row import GuestImportRow

REQUIRED_COLUMNS = ("Pseudo", "Nom & Prénom", "Statut", "Invités", "ID Réponse")


class InvalidGuestCsv(ValueError):
    """The file is not a CSV export of the sheet: bad encoding, or a required column missing."""


def parse_guest_csv(content: bytes) -> tuple[GuestImportRow, ...]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InvalidGuestCsv("not UTF-8") from exc
    reader = csv.DictReader(io.StringIO(text, newline=""), restval="", strict=True)
    try:
        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise InvalidGuestCsv(f"missing columns: {', '.join(sorted(missing))}")
        return tuple(
            GuestImportRow(
                line=reader.line_num,
                pseudo=row["Pseudo"],
                fullname=row["Nom & Prénom"],
                status=row["Statut"],
                invites=row["Invités"],
                response_id=row["ID Réponse"],
            )
            for row in reader
        )
    except csv.Error as exc:
        raise InvalidGuestCsv(str(exc)) from exc
