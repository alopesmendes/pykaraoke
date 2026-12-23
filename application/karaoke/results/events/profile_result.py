from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    pseudo: str
    fullname: str
    is_staff: bool
    is_verified: bool
