from dataclasses import dataclass


@dataclass(frozen=True)
class SignInCommand:
    pseudo: str
    password: str
