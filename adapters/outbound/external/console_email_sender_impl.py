"""Email the code through Django's own mail: the console or mailpit while developing.

The factory picks this only with DEBUG on and no Brevo key. Production never falls back to it.
"""

from django.core.mail import send_mail

from adapters.outbound.external.verification_message_text import email_text
from application.karaoke.ports.gateways.verification_code_sender import VerificationCodeSender
from domain.karaoke.exceptions.verification_exceptions import CodeNotSent


class ConsoleEmailSenderImpl(VerificationCodeSender):
    def __init__(self, *, from_email: str) -> None:
        self._from_email = from_email

    def send(self, contact: str, code: str, language: str) -> None:
        text = email_text(code, language)
        try:
            send_mail(text.subject, text.body, self._from_email, [contact])
        except OSError as exc:
            raise CodeNotSent("the mail server did not take the code") from exc
