from dataclasses import dataclass


@dataclass(frozen=True)
class GuestImportRowError:
    line: int
    code: str
