"""Email the reset link through Brevo's HTTPS API, with the same setup as the verification code.

The sender address must be a verified sender in the Brevo account.
"""

from http.client import HTTPException

from adapters.outbound.external.brevo_email_sender_impl import BREVO_SEND_URL
from adapters.outbound.external.json_post import PostJson, post_json
from adapters.outbound.external.reset_message_text import reset_email_text
from adapters.outbound.external.verification_message_text import SITE
from application.karaoke.ports.gateways.password_reset_link_sender import PasswordResetLinkSender
from domain.karaoke.exceptions.password_reset_exceptions import ResetLinkNotSent


class BrevoResetLinkSenderImpl(PasswordResetLinkSender):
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

    def send(self, email: str, link: str, language: str) -> None:
        text = reset_email_text(link, language)
        try:
            self._post_json(
                BREVO_SEND_URL,
                headers={"api-key": self._api_key, "accept": "application/json"},
                body={
                    "sender": self._sender,
                    "to": [{"email": email}],
                    "subject": text.subject,
                    "textContent": text.body,
                },
            )
        except (OSError, ValueError, HTTPException) as exc:
            # The message never holds the address or the link.
            raise ResetLinkNotSent("the email provider did not take the reset link") from exc
