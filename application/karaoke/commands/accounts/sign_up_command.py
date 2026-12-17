from dataclasses import dataclass


@dataclass(frozen=True)
class SignUpCommand:
    fullname: str
    pseudo: str
    password: str
