from dataclasses import dataclass

from application.karaoke.ports.gateways.password_reset_link_sender import PasswordResetLinkSender
from domain.karaoke.exceptions.password_reset_exceptions import ResetLinkNotSent


@dataclass(frozen=True)
class SentLink:
    email: str
    link: str
    language: str


class FakePasswordResetLinkSender(PasswordResetLinkSender):
    def __init__(self):
        self.sent: list[SentLink] = []
        # Set to True to make the next send fail, as a provider timeout would.
        self.fail_next = False

    def send(self, email: str, link: str, language: str) -> None:
        if self.fail_next:
            self.fail_next = False
            raise ResetLinkNotSent()
        self.sent.append(SentLink(email=email, link=link, language=language))

    def count(self) -> int:
        """Test helper: how many links went out."""
        return len(self.sent)
