import pytest

from adapters.outbound.external import console_reset_link_sender_impl
from adapters.outbound.external.console_reset_link_sender_impl import ConsoleResetLinkSenderImpl
from domain.karaoke.exceptions.password_reset_exceptions import ResetLinkNotSent

LINK = "https://karaoke.example/reset-password.html#token=secret-token-value"


def test_the_link_goes_out_through_django_mail(mailoutbox):
    ConsoleResetLinkSenderImpl(from_email="noreply@example.com").send(
        "marie@example.com", LINK, "fr"
    )

    [mail] = mailoutbox
    assert mail.to == ["marie@example.com"]
    assert mail.from_email == "noreply@example.com"
    assert LINK in mail.body


def test_a_mail_server_failure_becomes_not_sent_without_the_address_or_the_link(monkeypatch):
    def refuse(*args, **kwargs):
        raise ConnectionRefusedError("no server")

    monkeypatch.setattr(console_reset_link_sender_impl, "send_mail", refuse)

    with pytest.raises(ResetLinkNotSent) as refused:
        ConsoleResetLinkSenderImpl(from_email="noreply@example.com").send(
            "marie@example.com", LINK, "fr"
        )

    assert "marie@example.com" not in str(refused.value)
    assert "secret-token-value" not in str(refused.value)
