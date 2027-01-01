from dataclasses import dataclass


@dataclass(frozen=True)
class GuestImportRow:
    """One row of the sheet, as text. The use case checks it, so the parser only reads it."""

    line: int
    pseudo: str
    fullname: str
    status: str
    invites: str
    response_id: str
