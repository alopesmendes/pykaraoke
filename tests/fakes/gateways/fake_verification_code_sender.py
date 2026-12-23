from application.karaoke.ports.gateways.verification_code_sender import VerificationCodeSender
from domain.karaoke.exceptions.verification_exceptions import CodeNotSent


class FakeVerificationCodeSender(VerificationCodeSender):
    """Records what it was asked to send. With `fail`, it refuses as a provider outage would."""

    def __init__(self, *, fail: bool = False):
        self.fail = fail
        self.sent: list[tuple[str, str, str]] = []

    def send(self, contact: str, code: str, language: str) -> None:
        if self.fail:
            raise CodeNotSent("the provider is down")
        self.sent.append((contact, code, language))
