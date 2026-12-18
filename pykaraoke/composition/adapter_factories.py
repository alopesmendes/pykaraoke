"""The only place that picks a real adapter. One function per port, named after the port."""

import functools

from django.conf import settings

from adapters.outbound.db.karaoke.repositories.ban_repository_impl import BanRepositoryImpl
from adapters.outbound.db.karaoke.repositories.duet_request_repository_impl import (
    DuetRequestRepositoryImpl,
)
from adapters.outbound.db.karaoke.repositories.event_repository_impl import EventRepositoryImpl
from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
    ParticipantRepositoryImpl,
)
from adapters.outbound.db.karaoke.repositories.participation_repository_impl import (
    ParticipationRepositoryImpl,
)
from adapters.outbound.db.karaoke.repositories.song_repository_impl import SongRepositoryImpl
from adapters.outbound.external.song_metadata_gateway_impl import SongMetadataGatewayImpl
from adapters.outbound.security.password_hasher_impl import PasswordHasherImpl
from adapters.outbound.security.token_issuer_impl import TokenIssuerImpl
from application.karaoke.ports.gateways.song_metadata_gateway import SongMetadataGateway
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.ports.security.password_hasher import PasswordHasher
from application.karaoke.ports.security.token_issuer import TokenIssuer


def event_repository() -> EventRepository:
    return EventRepositoryImpl()


def participation_repository() -> ParticipationRepository:
    return ParticipationRepositoryImpl()


def participant_repository() -> ParticipantRepository:
    return ParticipantRepositoryImpl()


def ban_repository() -> BanRepository:
    return BanRepositoryImpl()


def song_repository() -> SongRepository:
    return SongRepositoryImpl()


def duet_request_repository() -> DuetRequestRepository:
    return DuetRequestRepositoryImpl()


def password_hasher() -> PasswordHasher:
    return PasswordHasherImpl()


def token_issuer() -> TokenIssuer:
    return TokenIssuerImpl()


# Cached, unlike the others: the instance keeps the Spotify token until it expires.
@functools.cache
def song_metadata_gateway() -> SongMetadataGateway:
    return SongMetadataGatewayImpl(
        youtube_api_key=settings.YOUTUBE_API_KEY,
        spotify_client_id=settings.SPOTIFY_CLIENT_ID,
        spotify_client_secret=settings.SPOTIFY_CLIENT_SECRET,
    )
