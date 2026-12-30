from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.exceptions.password_reset_exceptions import InvalidResetLimit


@dataclass(frozen=True)
class ResetLimitState:
    """How many reset requests an account made lately. Kept on the account, holds no contact data.

    It survives the admin's decision, which deletes the request itself.
    """

    last_requested_at: datetime | None = None
    window_started_at: datetime | None = None
    count: int = 0

    def __post_init__(self) -> None:
        if self.count < 0:
            raise InvalidResetLimit("count cannot be negative")
        # Before any request both dates are empty; after one, both are set.
        if (self.count == 0) != (self.last_requested_at is None):
            raise InvalidResetLimit("the last request and the count must agree")
        if (self.count == 0) != (self.window_started_at is None):
            raise InvalidResetLimit("the window start and the count must agree")
        for moment in (self.last_requested_at, self.window_started_at):
            # tzinfo can be set while the offset is still None, so ask for the offset.
            if moment is not None and moment.utcoffset() is None:
                raise InvalidResetLimit("dates need a timezone")
