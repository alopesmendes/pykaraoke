"""Email the code through Brevo's HTTPS API. Render's free plan blocks SMTP ports.

The sender address must be a verified sender in the Brevo account.
"""

from http.client import HTTPException

from adapters.outbound.external.json_post import PostJson, post_json
from adapters.outbound.external.verification_message_text import SITE, email_text
from application.karaoke.ports.gateways.verification_code_sender import VerificationCodeSender
from domain.karaoke.exceptions.verification_exceptions import CodeNotSent

BREVO_SEND_URL = "https://api.brevo.com/v3/smtp/email"


class BrevoEmailSenderImpl(VerificationCodeSender):
    def __init__(
        self,
        *,
        api_key: str,
        sender_email: str,
        sender_name: str = SITE,
        post_json: PostJson = post_json,
    ) -> None:
        self._api_key = api_key
        self._sender = {"name": sender_name, "email": sender_email}
        self._post_json = post_json

    def send(self, contact: str, code: str, language: str) -> None:
        text = email_text(code, language)
        try:
            self._post_json(
                BREVO_SEND_URL,
                headers={"api-key": self._api_key, "accept": "application/json"},
                body={
                    "sender": self._sender,
                    "to": [{"email": contact}],
                    "subject": text.subject,
                    "textContent": text.body,
                },
            )
        except (OSError, ValueError, HTTPException) as exc:
            # The message never holds the contact or the code.
            raise CodeNotSent("the email provider did not take the code") from exc
