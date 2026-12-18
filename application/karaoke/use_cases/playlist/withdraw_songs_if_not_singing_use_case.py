"""After any change of place: a person not going, or refused, loses their songs."""

from application.karaoke.commands.playlist.withdraw_songs_command import WithdrawSongsCommand
from application.karaoke.commands.playlist.withdraw_songs_if_not_singing_command import (
    WithdrawSongsIfNotSingingCommand,
)
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.playlist.withdraw_songs_use_case import WithdrawSongsUseCase
from domain.karaoke.entities.participation_entity import Intent, Placement


class WithdrawSongsIfNotSingingUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        songs: SongRepository,
        duets: DuetRequestRepository,
    ):
        self._participations = participations
        self._withdraw_songs = WithdrawSongsUseCase(events, songs, duets)

    def execute(self, command: WithdrawSongsIfNotSingingCommand) -> None:
        row = self._participations.get(command.event_id, command.participant_id)
        if row is None:
            return
        if row.intent is Intent.NOT_GOING or row.placement is Placement.REFUSED:
            self._withdraw_songs.execute(
                WithdrawSongsCommand(
                    participant_id=command.participant_id,
                    now=command.now,
                    event_id=command.event_id,
                )
            )
