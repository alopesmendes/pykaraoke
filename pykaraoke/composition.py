import functools
import uuid
from datetime import datetime

from django.conf import settings
from django.db import transaction

from adapters.outbound.db.karaoke.repositories.django_ban_repository import DjangoBanRepository
from adapters.outbound.db.karaoke.repositories.django_duet_request_repository import (
    DjangoDuetRequestRepository,
)
from adapters.outbound.db.karaoke.repositories.django_event_repository import DjangoEventRepository
from adapters.outbound.db.karaoke.repositories.django_participant_repository import (
    DjangoParticipantRepository,
)
from adapters.outbound.db.karaoke.repositories.django_participation_repository import (
    DjangoParticipationRepository,
)
from adapters.outbound.db.karaoke.repositories.django_song_repository import DjangoSongRepository
from adapters.outbound.external.http_song_metadata_gateway import HttpSongMetadataGateway
from adapters.outbound.security.django_password_hasher import DjangoPasswordHasher
from adapters.outbound.security.simple_jwt_token_issuer import SimpleJwtTokenIssuer
from application.karaoke.ports.security.token_issuer import TokenPair
from application.karaoke.use_cases.accounts.sign_in_use_case import SignInCommand, SignInUseCase
from application.karaoke.use_cases.accounts.sign_up_use_case import (
    SignUpCommand,
    SignUpResult,
    SignUpUseCase,
)
from application.karaoke.use_cases.events.ban_participant_use_case import (
    BanParticipantCommand,
    BanParticipantUseCase,
)
from application.karaoke.use_cases.events.check_global_ban_use_case import (
    CheckGlobalBanQuery,
    CheckGlobalBanUseCase,
)
from application.karaoke.use_cases.events.create_event_use_case import (
    CreateEventCommand,
    CreateEventUseCase,
)
from application.karaoke.use_cases.events.delete_event_use_case import (
    DeleteEventCommand,
    DeleteEventUseCase,
)
from application.karaoke.use_cases.events.get_open_event_use_case import (
    GetOpenEventQuery,
    GetOpenEventUseCase,
)
from application.karaoke.use_cases.events.get_own_participation_use_case import (
    GetOwnParticipationQuery,
    GetOwnParticipationUseCase,
)
from application.karaoke.use_cases.events.get_participant_history_use_case import (
    GetParticipantHistoryQuery,
    GetParticipantHistoryUseCase,
    HistoryEntry,
)
from application.karaoke.use_cases.events.get_profile_use_case import (
    GetProfileQuery,
    GetProfileUseCase,
    Profile,
)
from application.karaoke.use_cases.events.list_all_events_use_case import (
    AdminEventRow,
    ListAllEventsQuery,
    ListAllEventsUseCase,
)
from application.karaoke.use_cases.events.list_event_roster_use_case import (
    EventRoster,
    ListEventRosterQuery,
    ListEventRosterUseCase,
)
from application.karaoke.use_cases.events.list_open_events_use_case import (
    ListOpenEventsQuery,
    ListOpenEventsUseCase,
)
from application.karaoke.use_cases.events.override_placement_use_case import (
    OverridePlacementCommand,
    OverridePlacementUseCase,
)
from application.karaoke.use_cases.events.place_due_events_use_case import (
    PlaceDueEventsCommand,
    PlaceDueEventsUseCase,
)
from application.karaoke.use_cases.events.sign_up_to_event_use_case import (
    SignUpToEventCommand,
    SignUpToEventUseCase,
)
from application.karaoke.use_cases.events.unban_participant_use_case import (
    UnbanParticipantCommand,
    UnbanParticipantUseCase,
)
from application.karaoke.use_cases.events.update_participation_use_case import (
    UpdateParticipationCommand,
    UpdateParticipationUseCase,
)
from application.karaoke.use_cases.playlist.add_song_use_case import AddSongCommand, AddSongUseCase
from application.karaoke.use_cases.playlist.answer_duet_use_case import (
    AnswerDuetCommand,
    AnswerDuetUseCase,
)
from application.karaoke.use_cases.playlist.delete_song_use_case import (
    DeleteSongCommand,
    DeleteSongUseCase,
)
from application.karaoke.use_cases.playlist.get_budget_use_case import (
    Budget,
    GetBudgetQuery,
    GetBudgetUseCase,
)
from application.karaoke.use_cases.playlist.list_duet_inbox_use_case import (
    DuetInboxItem,
    ListDuetInboxQuery,
    ListDuetInboxUseCase,
)
from application.karaoke.use_cases.playlist.list_playlist_use_case import (
    ListPlaylistQuery,
    ListPlaylistUseCase,
    PlaylistPage,
)
from application.karaoke.use_cases.playlist.request_duet_use_case import (
    RequestDuetCommand,
    RequestDuetUseCase,
)
from application.karaoke.use_cases.playlist.update_song_use_case import (
    UpdateSongCommand,
    UpdateSongUseCase,
)
from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.entities.duet_request_entity import DuetRequest
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Participation
from domain.karaoke.entities.song_entity import Song

# Views call these functions, never a repository. This module wires adapters into use cases and
# sets the transaction boundaries. It holds no business rule.


def _events() -> DjangoEventRepository:
    return DjangoEventRepository()


def _participations() -> DjangoParticipationRepository:
    return DjangoParticipationRepository()


def _participants() -> DjangoParticipantRepository:
    return DjangoParticipantRepository()


def _bans() -> DjangoBanRepository:
    return DjangoBanRepository()


def _songs() -> DjangoSongRepository:
    return DjangoSongRepository()


def _duets() -> DjangoDuetRequestRepository:
    return DjangoDuetRequestRepository()


@functools.cache
def _metadata() -> HttpSongMetadataGateway:
    return HttpSongMetadataGateway(
        youtube_api_key=settings.YOUTUBE_API_KEY,
        spotify_client_id=settings.SPOTIFY_CLIENT_ID,
        spotify_client_secret=settings.SPOTIFY_CLIENT_SECRET,
    )


# Accounts


def sign_up(command: SignUpCommand) -> SignUpResult:
    return SignUpUseCase(_participants(), DjangoPasswordHasher(), SimpleJwtTokenIssuer()).execute(
        command
    )


def sign_in(command: SignInCommand) -> TokenPair:
    return SignInUseCase(
        _participants(), DjangoPasswordHasher(), SimpleJwtTokenIssuer(), _bans()
    ).execute(command)


# Events and participation


def create_event(command: CreateEventCommand) -> Event:
    return CreateEventUseCase(_events()).execute(command)


def list_all_events(*, now: datetime) -> list[AdminEventRow]:
    return ListAllEventsUseCase(_events(), _participations()).execute(ListAllEventsQuery(now=now))


def list_open_events(*, now: datetime) -> list[Event]:
    return ListOpenEventsUseCase(_events()).execute(ListOpenEventsQuery(now=now))


def get_open_event(*, event_id: uuid.UUID, now: datetime) -> Event:
    query = GetOpenEventQuery(event_id=event_id, now=now)
    return GetOpenEventUseCase(_events()).execute(query)


@transaction.atomic
def sign_up_to_event(command: SignUpToEventCommand) -> Participation:
    return SignUpToEventUseCase(_events(), _participations(), _bans()).execute(command)


def get_own_participation(query: GetOwnParticipationQuery) -> Participation:
    return GetOwnParticipationUseCase(_events(), _participations()).execute(query)


@transaction.atomic
def update_participation(command: UpdateParticipationCommand) -> Participation:
    return UpdateParticipationUseCase(
        _events(), _participations(), _bans(), _songs(), _duets()
    ).execute(command)


@transaction.atomic
def override_placement(command: OverridePlacementCommand) -> Participation:
    return OverridePlacementUseCase(_events(), _participations(), _songs(), _duets()).execute(
        command
    )


@transaction.atomic
def delete_event(command: DeleteEventCommand) -> None:
    DeleteEventUseCase(_events(), _participations(), _bans(), _songs(), _duets()).execute(command)


@transaction.atomic
def place_due_events(command: PlaceDueEventsCommand) -> None:
    PlaceDueEventsUseCase(_events(), _participations()).execute(command)


@transaction.atomic
def ban_participant(command: BanParticipantCommand) -> Ban:
    return BanParticipantUseCase(
        _events(), _participations(), _bans(), SimpleJwtTokenIssuer(), _songs(), _duets()
    ).execute(command)


def unban_participant(command: UnbanParticipantCommand) -> None:
    UnbanParticipantUseCase(_bans()).execute(command)


def is_globally_banned(participant_id: uuid.UUID) -> bool:
    query = CheckGlobalBanQuery(participant_id=participant_id)
    return CheckGlobalBanUseCase(_bans()).execute(query)


def list_event_roster(*, event_id: uuid.UUID) -> EventRoster:
    return ListEventRosterUseCase(_events(), _participations(), _participants()).execute(
        ListEventRosterQuery(event_id=event_id)
    )


def participant_history(*, participant_id: uuid.UUID) -> list[HistoryEntry]:
    return GetParticipantHistoryUseCase(_events(), _participations()).execute(
        GetParticipantHistoryQuery(participant_id=participant_id)
    )


def get_profile(query: GetProfileQuery) -> Profile:
    return GetProfileUseCase(_participants()).execute(query)


# Playlist, time budget and duets


@transaction.atomic
def add_song(command: AddSongCommand) -> Song:
    return AddSongUseCase(_events(), _participations(), _bans(), _songs(), _metadata()).execute(
        command
    )


@transaction.atomic
def update_song(command: UpdateSongCommand) -> Song:
    return UpdateSongUseCase(_events(), _participations(), _bans(), _songs(), _metadata()).execute(
        command
    )


@transaction.atomic
def delete_song(command: DeleteSongCommand) -> None:
    DeleteSongUseCase(_events(), _songs(), _duets()).execute(command)


def list_playlist(query: ListPlaylistQuery) -> PlaylistPage:
    return ListPlaylistUseCase(
        _events(), _participations(), _songs(), _duets(), _participants()
    ).execute(query)


def get_budget(query: GetBudgetQuery) -> Budget:
    return GetBudgetUseCase(_events(), _participations(), _songs()).execute(query)


@transaction.atomic
def request_duet(command: RequestDuetCommand) -> DuetRequest:
    return RequestDuetUseCase(_events(), _participations(), _bans(), _songs(), _duets()).execute(
        command
    )


@transaction.atomic
def answer_duet(command: AnswerDuetCommand) -> DuetRequest:
    return AnswerDuetUseCase(_events(), _songs(), _duets()).execute(command)


def list_duet_inbox(query: ListDuetInboxQuery) -> list[DuetInboxItem]:
    return ListDuetInboxUseCase(_events(), _songs(), _duets(), _participants()).execute(query)
