import pytest

from tests.fakes.builders.playlist_builders import add_event
from tests.fakes.gateways.fake_password_reset_link_sender import FakePasswordResetLinkSender
from tests.fakes.gateways.fake_song_metadata_gateway import FakeSongMetadataGateway
from tests.fakes.repositories.fake_ban_repository import FakeBanRepository
from tests.fakes.repositories.fake_duet_request_repository import FakeDuetRequestRepository
from tests.fakes.repositories.fake_event_repository import FakeEventRepository
from tests.fakes.repositories.fake_participant_repository import FakeParticipantRepository
from tests.fakes.repositories.fake_participation_repository import FakeParticipationRepository
from tests.fakes.repositories.fake_password_reset_request_repository import (
    FakePasswordResetRequestRepository,
)
from tests.fakes.repositories.fake_password_reset_token_repository import (
    FakePasswordResetTokenRepository,
)
from tests.fakes.repositories.fake_song_repository import FakeSongRepository
from tests.fakes.repositories.fake_verification_code_repository import (
    FakeVerificationCodeRepository,
)
from tests.fakes.security.fake_password_hasher import FakePasswordHasher
from tests.fakes.security.fake_token_issuer import FakeTokenIssuer


@pytest.fixture
def hasher():
    return FakePasswordHasher()


@pytest.fixture
def issuer():
    return FakeTokenIssuer()


@pytest.fixture
def events():
    return FakeEventRepository()


@pytest.fixture
def participations(events):
    return FakeParticipationRepository(events)


@pytest.fixture
def bans():
    return FakeBanRepository()


@pytest.fixture
def participants(participations, bans):
    return FakeParticipantRepository(participations, bans)


@pytest.fixture
def codes(participants):
    return FakeVerificationCodeRepository(participants)


@pytest.fixture
def reset_requests():
    return FakePasswordResetRequestRepository()


@pytest.fixture
def reset_tokens():
    return FakePasswordResetTokenRepository()


@pytest.fixture
def link_sender():
    return FakePasswordResetLinkSender()


@pytest.fixture
def songs():
    return FakeSongRepository()


@pytest.fixture
def duets():
    return FakeDuetRequestRepository()


@pytest.fixture
def metadata():
    return FakeSongMetadataGateway()


@pytest.fixture
def event(events):
    """An event of 180 minutes for 3 singers, with a sign-up deadline in the past."""
    return add_event(events)
