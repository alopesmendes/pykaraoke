"""The reset-link sender when reset emails are off: production with no Brevo key.

It sends nothing and logs nothing, so the link and the address never reach the logs. The admin
sees the refusal and can tell the person another way.
"""

from application.karaoke.ports.gateways.password_reset_link_sender import PasswordResetLinkSender
from domain.karaoke.exceptions.password_reset_exceptions import ResetLinkUnavailable


class OffResetLinkSenderImpl(PasswordResetLinkSender):
    def send(self, email: str, link: str, language: str) -> None:
        raise ResetLinkUnavailable()
