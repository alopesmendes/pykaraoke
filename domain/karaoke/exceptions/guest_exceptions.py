from domain.karaoke.exceptions.base_exceptions import KaraokeError


class InvalidGuestRow(KaraokeError):
    """One row of a guest import breaks a rule. `code` names the rule, for the import report."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code
