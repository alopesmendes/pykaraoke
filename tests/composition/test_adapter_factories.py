"""Which sender a channel gets, and when a channel is off. The suite runs on the prod settings."""

import pytest

from adapters.outbound.external.brevo_email_sender_impl import BrevoEmailSenderImpl
from adapters.outbound.external.brevo_reset_link_sender_impl import BrevoResetLinkSenderImpl
from adapters.outbound.external.console_email_sender_impl import ConsoleEmailSenderImpl
from adapters.outbound.external.console_reset_link_sender_impl import ConsoleResetLinkSenderImpl
from adapters.outbound.external.off_reset_link_sender_impl import OffResetLinkSenderImpl
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from pykaraoke.composition.adapter_factories import (
    available_channels,
    password_reset_link_sender,
    verification_code_sender,
)

EMAIL = VerificationChannel.EMAIL
SMS = VerificationChannel.SMS


@pytest.fixture(autouse=True)
def nothing_configured(settings):
    settings.DEBUG = False
    settings.BREVO_API_KEY = ""
    settings.EMAIL_FROM = ""


@pytest.fixture
def email_keys(settings):
    settings.BREVO_API_KEY = "xkeysib-test"
    settings.EMAIL_FROM = "noreply@example.com"


def test_in_production_with_no_keys_email_is_off_and_does_not_fall_back_to_the_console():
    assert available_channels() == []
    with pytest.raises(ValueError):
        verification_code_sender(EMAIL)


@pytest.mark.usefixtures("email_keys")
def test_in_production_email_keys_turn_email_on():
    assert available_channels() == [EMAIL]
    assert isinstance(verification_code_sender(EMAIL), BrevoEmailSenderImpl)


@pytest.mark.parametrize("missing", ["BREVO_API_KEY", "EMAIL_FROM"])
@pytest.mark.usefixtures("email_keys")
def test_email_stays_off_when_the_key_or_the_sender_is_missing(settings, missing):
    setattr(settings, missing, "")

    assert available_channels() == []
    with pytest.raises(ValueError):
        verification_code_sender(EMAIL)


def test_with_debug_on_email_falls_back_to_django_mail(settings):
    settings.DEBUG = True

    assert available_channels() == [EMAIL]
    assert isinstance(verification_code_sender(EMAIL), ConsoleEmailSenderImpl)


@pytest.mark.usefixtures("email_keys")
def test_with_debug_on_real_keys_still_win(settings):
    settings.DEBUG = True

    assert isinstance(verification_code_sender(EMAIL), BrevoEmailSenderImpl)


@pytest.mark.usefixtures("email_keys")
@pytest.mark.parametrize("debug", [False, True])
def test_sms_is_not_offered_yet(settings, debug):
    settings.DEBUG = debug

    assert SMS not in available_channels()
    with pytest.raises(ValueError):
        verification_code_sender(SMS)


def test_in_production_with_no_keys_the_reset_link_is_off_and_never_the_console():
    sender = password_reset_link_sender()

    assert isinstance(sender, OffResetLinkSenderImpl)


@pytest.mark.usefixtures("email_keys", "reset_page")
def test_in_production_email_keys_send_the_reset_link_through_brevo():
    assert isinstance(password_reset_link_sender(), BrevoResetLinkSenderImpl)


@pytest.mark.usefixtures("reset_page")
def test_with_debug_on_the_reset_link_goes_to_django_mail(settings):
    settings.DEBUG = True

    assert isinstance(password_reset_link_sender(), ConsoleResetLinkSenderImpl)


@pytest.mark.usefixtures("email_keys", "reset_page")
def test_with_debug_on_and_keys_the_reset_link_still_goes_through_brevo(settings):
    settings.DEBUG = True

    assert isinstance(password_reset_link_sender(), BrevoResetLinkSenderImpl)


@pytest.fixture
def reset_page(settings):
    settings.FRONTEND_ORIGIN = "https://karaoke.example"


@pytest.mark.usefixtures("email_keys", "reset_page")
def test_without_a_reset_page_the_reset_link_is_off_even_with_keys(settings):
    settings.FRONTEND_ORIGIN = ""

    assert isinstance(password_reset_link_sender(), OffResetLinkSenderImpl)
