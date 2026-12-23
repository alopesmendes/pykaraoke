from dataclasses import dataclass, field


@dataclass(frozen=True)
class SendCodeCommand:
    # Hidden from repr, so a log line that prints the command shows neither of them.
    contact: str = field(repr=False)
    code: str = field(repr=False)
    language: str
