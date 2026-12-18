"""Wiring of the playlist, time budget and duet use cases."""

from django.db import transaction

from application.karaoke.commands.playlist.add_song_command import AddSongCommand
from application.karaoke.commands.playlist.answer_duet_command import AnswerDuetCommand
from application.karaoke.commands.playlist.delete_song_command import DeleteSongCommand
from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.commands.playlist.update_song_command import UpdateSongCommand
from application.karaoke.queries.playlist.get_budget_query import GetBudgetQuery
from application.karaoke.queries.playlist.list_duet_inbox_query import ListDuetInboxQuery
from application.karaoke.queries.playlist.list_playlist_query import ListPlaylistQuery
from application.karaoke.results.playlist.budget_result import Budget
from application.karaoke.results.playlist.duet_inbox_item_result import DuetInboxItem
from application.karaoke.results.playlist.playlist_page_result import PlaylistPage
from application.karaoke.use_cases.playlist.add_song_use_case import AddSongUseCase
from application.karaoke.use_cases.playlist.answer_duet_use_case import AnswerDuetUseCase
from application.karaoke.use_cases.playlist.delete_song_use_case import DeleteSongUseCase
from application.karaoke.use_cases.playlist.get_budget_use_case import GetBudgetUseCase
from application.karaoke.use_cases.playlist.list_duet_inbox_use_case import ListDuetInboxUseCase
from application.karaoke.use_cases.playlist.list_playlist_use_case import ListPlaylistUseCase
from application.karaoke.use_cases.playlist.request_duet_use_case import RequestDuetUseCase
from application.karaoke.use_cases.playlist.update_song_use_case import UpdateSongUseCase
from domain.karaoke.entities.duet_request_entity import DuetRequest
from domain.karaoke.entities.song_entity import Song
from pykaraoke.composition.adapter_factories import (
    ban_repository,
    duet_request_repository,
    event_repository,
    participant_repository,
    participation_repository,
    song_metadata_gateway,
    song_repository,
)


@transaction.atomic
def add_song(command: AddSongCommand) -> Song:
    return AddSongUseCase(
        event_repository(),
        participation_repository(),
        ban_repository(),
        song_repository(),
        song_metadata_gateway(),
    ).execute(command)


@transaction.atomic
def update_song(command: UpdateSongCommand) -> Song:
    return UpdateSongUseCase(
        event_repository(),
        participation_repository(),
        ban_repository(),
        song_repository(),
        song_metadata_gateway(),
    ).execute(command)


@transaction.atomic
def delete_song(command: DeleteSongCommand) -> None:
    DeleteSongUseCase(event_repository(), song_repository(), duet_request_repository()).execute(
        command
    )


def list_playlist(query: ListPlaylistQuery) -> PlaylistPage:
    return ListPlaylistUseCase(
        event_repository(),
        participation_repository(),
        song_repository(),
        duet_request_repository(),
        participant_repository(),
    ).execute(query)


def get_budget(query: GetBudgetQuery) -> Budget:
    return GetBudgetUseCase(
        event_repository(), participation_repository(), song_repository()
    ).execute(query)


@transaction.atomic
def request_duet(command: RequestDuetCommand) -> DuetRequest:
    return RequestDuetUseCase(
        event_repository(),
        participation_repository(),
        ban_repository(),
        song_repository(),
        duet_request_repository(),
    ).execute(command)


@transaction.atomic
def answer_duet(command: AnswerDuetCommand) -> DuetRequest:
    return AnswerDuetUseCase(
        event_repository(), song_repository(), duet_request_repository()
    ).execute(command)


def list_duet_inbox(query: ListDuetInboxQuery) -> list[DuetInboxItem]:
    return ListDuetInboxUseCase(
        event_repository(), song_repository(), duet_request_repository(), participant_repository()
    ).execute(query)
