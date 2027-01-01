"""Read the CSV export of the sign-up sheet into import rows.

The export has a title and a summary, then one table per section (confirmed, waiting, cancelled),
each with its own header. A header cell may carry a note in brackets, such as
`ID Réponse (ne pas modifier)`. Blank rows and placeholder rows are skipped. It reads only: the
rules are in the use case.
"""

import csv
import io
import re

from application.karaoke.commands.guests.guest_import_row import GuestImportRow

REQUIRED_COLUMNS = ("Pseudo", "Nom & Prénom", "Statut", "Invités", "ID Réponse")
_NOTE = re.compile(r"\s*\(.*\)\s*$")


class InvalidGuestCsv(ValueError):
    """The file is not a CSV export of the sheet: bad encoding, or no table with the columns."""


def _cell(row: list[str], index: int) -> str:
    return row[index].strip() if index < len(row) else ""


def _header(row: list[str]) -> dict[str, int] | None:
    """The column positions, when this row is a table header; otherwise None."""
    names = [_NOTE.sub("", cell).strip() for cell in row]
    if not set(REQUIRED_COLUMNS) <= set(names):
        return None
    return {name: names.index(name) for name in REQUIRED_COLUMNS}


def parse_guest_csv(content: bytes) -> tuple[GuestImportRow, ...]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InvalidGuestCsv("not UTF-8") from exc
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    rows: list[GuestImportRow] = []
    columns: dict[str, int] | None = None
    found_table = False
    try:
        for row in reader:
            header = _header(row)
            if header is not None:
                columns, found_table = header, True
                continue
            if not any(cell.strip() for cell in row):
                columns = None
                continue
            if columns is None:
                continue
            pseudo = _cell(row, columns["Pseudo"])
            fullname = _cell(row, columns["Nom & Prénom"])
            if not pseudo and not fullname:
                continue  # a placeholder such as "Aucune personne pour le moment"
            rows.append(
                GuestImportRow(
                    line=reader.line_num,
                    pseudo=pseudo,
                    fullname=fullname,
                    status=_cell(row, columns["Statut"]),
                    invites=_cell(row, columns["Invités"]),
                    response_id=_cell(row, columns["ID Réponse"]),
                )
            )
    except csv.Error as exc:
        raise InvalidGuestCsv(str(exc)) from exc
    if not found_table:
        raise InvalidGuestCsv(f"missing columns: {', '.join(sorted(REQUIRED_COLUMNS))}")
    return tuple(rows)
