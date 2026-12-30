from dataclasses import dataclass


@dataclass(frozen=True)
class DemoteAdminCommand:
    pseudo: str
