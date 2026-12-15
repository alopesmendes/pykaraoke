import functools
import uuid
from datetime import datetime

from django.conf import settings
from django.db import transaction

from application.karaoke import services
from application.karaoke.interfaces import TokenPair
from domain.karaoke.entities import DuetStatus, Event, Participation, Placement
from infrastructure.db.karaoke.repositories import (
    DjangoBanRepository,
    DjangoDuetRequestRepository,
    DjangoEventRepository,
    DjangoParticipantRepository,
    DjangoParticipationRepository,
    DjangoSongRepository,
)
from infrastructure.external.song_metadata import SongMetadataClient
from infrastructure.security.hasher import DjangoPasswordHasher
from infrastructure.security.tokens import SimpleJwtTokenIssuer


def sign_up(*, fullname: str, pseudo: str, password: str) -> services.SignUpResult:
    return services.sign_up(
        DjangoParticipantRepository(),
        DjangoPasswordHasher(),
        SimpleJwtTokenIssuer(),
        fullname=fullname,
        pseudo=pseudo,
        password=password,
    )


def sign_in(*, pseudo: str, password: str) -> TokenPair:
    return services.sign_in(
        DjangoParticipantRepository(),
        DjangoPasswordHasher(),
        SimpleJwtTokenIssuer(),
        DjangoBanRepository(),
        pseudo=pseudo,
        password=password,
    )


# Events and participation. Views call these, never the repositories directly.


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
def _metadata() -> SongMetadataClient:
    return SongMetadataClient(
        youtube_api_key=settings.YOUTUBE_API_KEY,
        spotify_client_id=settings.SPOTIFY_CLIENT_ID,
        spotify_client_secret=settings.SPOTIFY_CLIENT_SECRET,
    )


def create_event(**fields) -> Event:
    return services.create_event(_events(), **fields)


def list_all_events(*, now: datetime):
    return services.list_all_events(_events(), _participations(), now=now)


def list_open_events(*, now: datetime) -> list[Event]:
    return services.list_open_events(_events(), now=now)


def get_open_event(*, event_id: uuid.UUID, now: datetime) -> Event:
    return services.get_open_event(_events(), event_id=event_id, now=now)


@transaction.atomic
def sign_up_to_event(**fields) -> Participation:
    return services.sign_up_to_event(_events(), _participations(), _bans(), **fields)


def get_own_participation(**fields) -> Participation:
    return services.get_own_participation(_events(), _participations(), **fields)


@transaction.atomic
def update_participation(**fields) -> Participation:
    participation = services.update_participation(_events(), _participations(), _bans(), **fields)
    services.withdraw_if_not_singing(
        _events(),
        _participations(),
        _songs(),
        _duets(),
        event_id=fields["event_id"],
        participant_id=fields["participant_id"],
        now=fields["now"],
    )
    return participation


def _withdraw(participant_id: uuid.UUID, event_id: uuid.UUID | None, now: datetime) -> None:
    services.withdraw_songs(
        _events(), _songs(), _duets(), participant_id=participant_id, now=now, event_id=event_id
    )


@transaction.atomic
def delete_event(**fields) -> None:
    # The playlist goes first. If the event has started, the refusal below raises, and this whole
    # function is one transaction, so the removal is rolled back with it.
    services.remove_playlist(_songs(), _duets(), event_id=fields["event_id"])
    services.delete_event(_events(), _participations(), _bans(), **fields)


@transaction.atomic
def ban_participant(**fields):
    ban = services.ban_participant(
        _events(), _participations(), _bans(), SimpleJwtTokenIssuer(), **fields
    )
    _withdraw(fields["participant_id"], fields["event_id"], fields["now"])
    return ban


def unban_participant(**fields) -> None:
    return services.unban_participant(_bans(), **fields)


def is_globally_banned(participant_id: uuid.UUID) -> bool:
    return services.is_globally_banned(_bans(), participant_id)


@transaction.atomic
def override_placement(*, placement: Placement, now: datetime, **fields) -> Participation:
    updated = services.override_placement(
        _events(), _participations(), placement=placement, **fields
    )
    services.withdraw_if_not_singing(
        _events(),
        _participations(),
        _songs(),
        _duets(),
        event_id=fields["event_id"],
        participant_id=fields["participant_id"],
        now=now,
    )
    return updated


# Playlist, time budget and duets. Views call these, never the repositories directly.


@transaction.atomic
def add_song(**fields):
    return services.add_song(_events(), _participations(), _bans(), _songs(), _metadata(), **fields)


@transaction.atomic
def update_song(**fields):
    return services.update_song(
        _events(), _participations(), _bans(), _songs(), _metadata(), **fields
    )


@transaction.atomic
def delete_song(**fields) -> None:
    return services.delete_song(_events(), _songs(), _duets(), **fields)


def list_playlist(**fields):
    return services.list_playlist(
        _events(), _participations(), _songs(), _duets(), _participants(), **fields
    )


def get_budget(**fields):
    return services.get_budget(_events(), _participations(), _songs(), **fields)


@transaction.atomic
def request_duet(**fields):
    return services.request_duet(
        _events(), _participations(), _bans(), _songs(), _duets(), **fields
    )


@transaction.atomic
def answer_duet(*, status: DuetStatus, **fields):
    return services.answer_duet(_events(), _songs(), _duets(), status=status, **fields)


def list_event_roster(*, event_id: uuid.UUID):
    return services.list_event_roster(
        _events(), _participations(), _participants(), event_id=event_id
    )


def get_profile(*, participant_id: uuid.UUID, is_staff: bool):
    return services.get_profile(_participants(), participant_id=participant_id, is_staff=is_staff)


def list_duet_inbox(**fields):
    return services.list_duet_inbox(_events(), _songs(), _duets(), _participants(), **fields)


def participant_history(*, participant_id: uuid.UUID):
    return services.participant_history(_events(), _participations(), participant_id=participant_id)
