import pytest

from application.karaoke.commands.accounts.send_code_command import SendCodeCommand
from application.karaoke.use_cases.accounts.send_code_use_case import SendCodeUseCase
from domain.karaoke.exceptions.verification_exceptions import CodeNotSent
from tests.fakes.gateways.fake_verification_code_sender import FakeVerificationCodeSender

COMMAND = SendCodeCommand(contact="marie@example.com", code="123456", language="ja")


def test_the_sender_gets_the_contact_the_code_and_the_language():
    sender = FakeVerificationCodeSender()

    SendCodeUseCase(sender).execute(COMMAND)

    assert sender.sent == [("marie@example.com", "123456", "ja")]


def test_a_refusal_from_the_provider_reaches_the_caller():
    with pytest.raises(CodeNotSent):
        SendCodeUseCase(FakeVerificationCodeSender(fail=True)).execute(COMMAND)


def test_the_command_hides_the_contact_and_the_code_from_repr():
    assert "marie@example.com" not in repr(COMMAND)
    assert "123456" not in repr(COMMAND)
