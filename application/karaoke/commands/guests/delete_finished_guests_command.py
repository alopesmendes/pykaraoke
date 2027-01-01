from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DeleteFinishedGuestsCommand:
    now: datetime
