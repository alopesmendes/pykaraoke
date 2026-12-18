from dataclasses import dataclass


@dataclass(frozen=True)
class MakeAdminCommand:
    pseudo: str
