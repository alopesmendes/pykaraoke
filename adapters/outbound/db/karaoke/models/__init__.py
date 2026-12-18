"""Django discovers models here, so this package imports every one."""

from adapters.outbound.db.karaoke.models.ban_model import BanModel
from adapters.outbound.db.karaoke.models.duet_request_model import DuetRequestModel
from adapters.outbound.db.karaoke.models.event_model import EventModel
from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.participation_model import ParticipationModel
from adapters.outbound.db.karaoke.models.song_model import SongModel

__all__ = [
    "ParticipantModel",
    "EventModel",
    "ParticipationModel",
    "BanModel",
    "SongModel",
    "DuetRequestModel",
]
