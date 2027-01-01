"""Wiring of the event, participation and ban use cases."""

from django.db import transaction

from application.karaoke.commands.events.ban_participant_command import BanParticipantCommand
from application.karaoke.commands.events.create_event_command import CreateEventCommand
from application.karaoke.commands.events.delete_event_command import DeleteEventCommand
from application.karaoke.commands.events.override_placement_command import OverridePlacementCommand
from application.karaoke.commands.events.place_due_events_command import PlaceDueEventsCommand
from application.karaoke.commands.events.sign_up_to_event_command import SignUpToEventCommand
from application.karaoke.commands.events.unban_participant_command import UnbanParticipantCommand
from application.karaoke.commands.events.update_event_capacity_command import (
    UpdateEventCapacityCommand,
)
from application.karaoke.commands.events.update_participation_command import (
    UpdateParticipationCommand,
)
from application.karaoke.queries.events.check_global_ban_query import CheckGlobalBanQuery
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.queries.events.get_own_participation_query import GetOwnParticipationQuery
from application.karaoke.queries.events.get_participant_history_query import (
    GetParticipantHistoryQuery,
)
from application.karaoke.queries.events.get_profile_query import GetProfileQuery
from application.karaoke.queries.events.list_all_events_query import ListAllEventsQuery
from application.karaoke.queries.events.list_event_roster_query import ListEventRosterQuery
from application.karaoke.queries.events.list_open_events_query import ListOpenEventsQuery
from application.karaoke.results.events.admin_event_row_result import AdminEventRow
from application.karaoke.results.events.event_roster_result import EventRoster
from application.karaoke.results.events.history_entry_result import HistoryEntry
from application.karaoke.results.events.open_event_row_result import OpenEventRow
from application.karaoke.results.events.profile_result import Profile
from application.karaoke.use_cases.events.ban_participant_use_case import BanParticipantUseCase
from application.karaoke.use_cases.events.check_global_ban_use_case import CheckGlobalBanUseCase
from application.karaoke.use_cases.events.create_event_use_case import CreateEventUseCase
from application.karaoke.use_cases.events.delete_event_use_case import DeleteEventUseCase
from application.karaoke.use_cases.events.get_open_event_row_use_case import GetOpenEventRowUseCase
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from application.karaoke.use_cases.events.get_own_participation_use_case import (
    GetOwnParticipationUseCase,
)
from application.karaoke.use_cases.events.get_participant_history_use_case import (
    GetParticipantHistoryUseCase,
)
from application.karaoke.use_cases.events.get_profile_use_case import GetProfileUseCase
from application.karaoke.use_cases.events.list_all_events_use_case import ListAllEventsUseCase
from application.karaoke.use_cases.events.list_event_roster_use_case import ListEventRosterUseCase
from application.karaoke.use_cases.events.list_open_events_use_case import ListOpenEventsUseCase
from application.karaoke.use_cases.events.override_placement_use_case import (
    OverridePlacementUseCase,
)
from application.karaoke.use_cases.events.place_due_events_use_case import PlaceDueEventsUseCase
from application.karaoke.use_cases.events.sign_up_to_event_use_case import SignUpToEventUseCase
from application.karaoke.use_cases.events.unban_participant_use_case import UnbanParticipantUseCase
from application.karaoke.use_cases.events.update_event_capacity_use_case import (
    UpdateEventCapacityUseCase,
)
from application.karaoke.use_cases.events.update_participation_use_case import (
    UpdateParticipationUseCase,
)
from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Participation
from pykaraoke.composition.adapter_factories import (
    ban_repository,
    duet_request_repository,
    event_repository,
    participant_repository,
    participation_repository,
    song_repository,
    token_issuer,
)


def create_event(command: CreateEventCommand) -> Event:
    return CreateEventUseCase(event_repository()).execute(command)


def list_all_events(query: ListAllEventsQuery) -> list[AdminEventRow]:
    return ListAllEventsUseCase(event_repository(), participation_repository()).execute(query)


def list_open_events(query: ListOpenEventsQuery) -> list[OpenEventRow]:
    return ListOpenEventsUseCase(event_repository(), participation_repository()).execute(query)


def get_open_event(query: GetOpenEventQuery) -> Event:
    return GetOpenEventUseCase(event_repository()).execute(query)


def get_open_event_row(query: GetOpenEventQuery) -> OpenEventRow:
    return GetOpenEventRowUseCase(event_repository(), participation_repository()).execute(query)


@transaction.atomic
def sign_up_to_event(command: SignUpToEventCommand) -> Participation:
    return SignUpToEventUseCase(
        event_repository(), participation_repository(), ban_repository()
    ).execute(command)


def get_own_participation(query: GetOwnParticipationQuery) -> Participation:
    return GetOwnParticipationUseCase(event_repository(), participation_repository()).execute(query)


@transaction.atomic
def update_participation(command: UpdateParticipationCommand) -> Participation:
    return UpdateParticipationUseCase(
        event_repository(),
        participation_repository(),
        ban_repository(),
        song_repository(),
        duet_request_repository(),
    ).execute(command)


@transaction.atomic
def override_placement(command: OverridePlacementCommand) -> Participation:
    return OverridePlacementUseCase(
        event_repository(), participation_repository(), song_repository(), duet_request_repository()
    ).execute(command)


@transaction.atomic
def update_event_capacity(command: UpdateEventCapacityCommand) -> Event:
    return UpdateEventCapacityUseCase(event_repository(), participation_repository()).execute(
        command
    )


@transaction.atomic
def delete_event(command: DeleteEventCommand) -> None:
    DeleteEventUseCase(
        event_repository(),
        participation_repository(),
        ban_repository(),
        song_repository(),
        duet_request_repository(),
    ).execute(command)


@transaction.atomic
def place_due_events(command: PlaceDueEventsCommand) -> None:
    PlaceDueEventsUseCase(event_repository(), participation_repository()).execute(command)


@transaction.atomic
def ban_participant(command: BanParticipantCommand) -> Ban:
    return BanParticipantUseCase(
        event_repository(),
        participation_repository(),
        ban_repository(),
        token_issuer(),
        song_repository(),
        duet_request_repository(),
        participant_repository(),
    ).execute(command)


def unban_participant(command: UnbanParticipantCommand) -> None:
    UnbanParticipantUseCase(ban_repository()).execute(command)


def is_globally_banned(query: CheckGlobalBanQuery) -> bool:
    return CheckGlobalBanUseCase(ban_repository()).execute(query)


def list_event_roster(query: ListEventRosterQuery) -> EventRoster:
    return ListEventRosterUseCase(
        event_repository(), participation_repository(), participant_repository()
    ).execute(query)


def participant_history(query: GetParticipantHistoryQuery) -> list[HistoryEntry]:
    return GetParticipantHistoryUseCase(event_repository(), participation_repository()).execute(
        query
    )


def get_profile(query: GetProfileQuery) -> Profile:
    return GetProfileUseCase(participant_repository()).execute(query)
