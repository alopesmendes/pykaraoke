from dataclasses import dataclass


@dataclass(frozen=True)
class GuestSignInCommand:
    pseudo: str
