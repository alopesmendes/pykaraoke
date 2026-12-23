import pytest

from adapters.outbound.external import console_email_sender_impl
from adapters.outbound.external.console_email_sender_impl import ConsoleEmailSenderImpl
from domain.karaoke.exceptions.verification_exceptions import CodeNotSent


def test_the_code_goes_out_through_django_mail(mailoutbox):
    ConsoleEmailSenderImpl(from_email="noreply@example.com").send(
        "marie@example.com", "123456", "fr"
    )

    [mail] = mailoutbox
    assert mail.to == ["marie@example.com"]
    assert mail.from_email == "noreply@example.com"
    assert "123456" in mail.body


def test_a_mail_server_failure_becomes_code_not_sent(monkeypatch):
    def refuse(*args, **kwargs):
        raise ConnectionRefusedError("no server")

    monkeypatch.setattr(console_email_sender_impl, "send_mail", refuse)

    with pytest.raises(CodeNotSent) as refused:
        ConsoleEmailSenderImpl(from_email="noreply@example.com").send(
            "marie@example.com", "123456", "fr"
        )

    assert "marie@example.com" not in str(refused.value)
