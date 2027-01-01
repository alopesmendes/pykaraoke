"""The only place that picks a real adapter. One function per port, named after the port."""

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
from adapters.outbound.db.karaoke.repositories.password_reset_request_repository_impl import (
    PasswordResetRequestRepositoryImpl,
)
from adapters.outbound.db.karaoke.repositories.password_reset_token_repository_impl import (
    PasswordResetTokenRepositoryImpl,
)
from adapters.outbound.db.karaoke.repositories.song_repository_impl import SongRepositoryImpl
from adapters.outbound.db.karaoke.repositories.verification_code_repository_impl import (
    VerificationCodeRepositoryImpl,
)
from adapters.outbound.external.brevo_email_sender_impl import BrevoEmailSenderImpl
from adapters.outbound.external.brevo_reset_link_sender_impl import BrevoResetLinkSenderImpl
from adapters.outbound.external.console_email_sender_impl import ConsoleEmailSenderImpl
from adapters.outbound.external.console_reset_link_sender_impl import ConsoleResetLinkSenderImpl
from adapters.outbound.external.off_reset_link_sender_impl import OffResetLinkSenderImpl
from adapters.outbound.external.song_metadata_gateway_impl import SongMetadataGatewayImpl
from adapters.outbound.security.password_hasher_impl import PasswordHasherImpl
from adapters.outbound.security.token_issuer_impl import TokenIssuerImpl
from application.karaoke.ports.gateways.password_reset_link_sender import PasswordResetLinkSender
from application.karaoke.ports.gateways.song_metadata_gateway import SongMetadataGateway
from application.karaoke.ports.gateways.verification_code_sender import VerificationCodeSender
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.password_reset_request_repository import (
    PasswordResetRequestRepository,
)
from application.karaoke.ports.repositories.password_reset_token_repository import (
    PasswordResetTokenRepository,
)
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.ports.repositories.verification_code_repository import (
    VerificationCodeRepository,
)
from application.karaoke.ports.security.password_hasher import PasswordHasher
from application.karaoke.ports.security.token_issuer import TokenIssuer
from domain.karaoke.entities.verification_channel_entity import VerificationChannel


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


def verification_code_repository() -> VerificationCodeRepository:
    return VerificationCodeRepositoryImpl()


def duet_request_repository() -> DuetRequestRepository:
    return DuetRequestRepositoryImpl()


def password_hasher() -> PasswordHasher:
    return PasswordHasherImpl()


def token_issuer() -> TokenIssuer:
    return TokenIssuerImpl()


def password_reset_request_repository() -> PasswordResetRequestRepository:
    return PasswordResetRequestRepositoryImpl()


def password_reset_token_repository() -> PasswordResetTokenRepository:
    return PasswordResetTokenRepositoryImpl()


def song_metadata_gateway() -> SongMetadataGateway:
    return SongMetadataGatewayImpl(youtube_api_key=settings.YOUTUBE_API_KEY)


def _email_configured() -> bool:
    return bool(settings.BREVO_API_KEY and settings.EMAIL_FROM)


def available_channels() -> list[VerificationChannel]:
    """The channels a person may pick. Email only: SMS is a separate, later issue.

    With DEBUG off, email is off until it has its keys. With DEBUG on it is always offered, and
    the code goes to the terminal or to mailpit.
    """
    return [VerificationChannel.EMAIL] if _email_configured() or settings.DEBUG else []


def verification_code_sender(channel: VerificationChannel) -> VerificationCodeSender:
    """The sender for a channel that `available_channels()` lists. Any other channel is a bug.

    The Django mail sender is for development. With DEBUG off it is never returned: the console
    mail backend would write the code and the address to the logs.
    """
    if channel not in available_channels():
        raise ValueError(f"the {channel.value} channel is off")
    if _email_configured():
        return BrevoEmailSenderImpl(
            api_key=settings.BREVO_API_KEY, sender_email=settings.EMAIL_FROM
        )
    return ConsoleEmailSenderImpl(from_email=settings.EMAIL_FROM or "pykaraoke@localhost")


def password_reset_link_sender() -> PasswordResetLinkSender:
    """The sender for the reset link. Same keys and rules as the verification code.

    With keys, Brevo. With DEBUG on and no keys, the Django mail backend. Otherwise off: production
    never falls back to the console, which would write the link and the address to the logs.
    """
    if not settings.FRONTEND_ORIGIN:
        # Without the page a link would point nowhere, so nothing goes out.
        return OffResetLinkSenderImpl()
    if _email_configured():
        return BrevoResetLinkSenderImpl(
            api_key=settings.BREVO_API_KEY, sender_email=settings.EMAIL_FROM
        )
    if settings.DEBUG:
        return ConsoleResetLinkSenderImpl(from_email=settings.EMAIL_FROM or "pykaraoke@localhost")
    return OffResetLinkSenderImpl()
