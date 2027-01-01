"""Email the reset link through Django's own mail: the console or mailpit while developing.

The factory picks this only with DEBUG on and no Brevo key. Production never falls back to it.
"""

from django.core.mail import send_mail

from adapters.outbound.external.reset_message_text import reset_email_text
from application.karaoke.ports.gateways.password_reset_link_sender import PasswordResetLinkSender
from domain.karaoke.exceptions.password_reset_exceptions import ResetLinkNotSent


class ConsoleResetLinkSenderImpl(PasswordResetLinkSender):
    def __init__(self, *, from_email: str) -> None:
        self._from_email = from_email

    def send(self, email: str, link: str, language: str) -> None:
        text = reset_email_text(link, language)
        try:
            send_mail(text.subject, text.body, self._from_email, [email])
        except OSError as exc:
            raise ResetLinkNotSent("the mail server did not take the reset link") from exc
