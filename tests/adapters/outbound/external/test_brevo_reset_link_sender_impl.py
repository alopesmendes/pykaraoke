import logging
from http.client import BadStatusLine, LineTooLong
from urllib.error import URLError

import pytest

from adapters.outbound.external.brevo_email_sender_impl import BREVO_SEND_URL
from adapters.outbound.external.brevo_reset_link_sender_impl import BrevoResetLinkSenderImpl
from domain.karaoke.exceptions.password_reset_exceptions import ResetLinkNotSent
from tests.fakes.gateways.fake_post_json import FakePostJson

CONTACT = "marie@example.com"
LINK = "https://karaoke.example/reset-password.html#token=secret-token-value"


def sender(post):
    return BrevoResetLinkSenderImpl(
        api_key="xkeysib-test", sender_email="noreply@example.com", post_json=post
    )


def test_the_request_goes_to_brevo_with_the_api_key():
    post = FakePostJson()

    sender(post).send(CONTACT, LINK, "fr")

    [(url, headers, _body)] = post.calls
    assert url == BREVO_SEND_URL == "https://api.brevo.com/v3/smtp/email"
    assert headers == {"api-key": "xkeysib-test", "accept": "application/json"}


def test_the_body_is_a_plain_text_email_to_one_person_with_the_link():
    post = FakePostJson()

    sender(post).send(CONTACT, LINK, "ja")

    [(_url, _headers, body)] = post.calls
    assert body["sender"] == {"name": "pykaraoke", "email": "noreply@example.com"}
    assert body["to"] == [{"email": CONTACT}]
    assert body["subject"] == "pykaraoke：パスワードの再設定"
    assert LINK in body["textContent"]
    assert "htmlContent" not in body


@pytest.mark.parametrize(
    "failure",
    [TimeoutError(), URLError("down"), OSError("reset"), BadStatusLine("x"), LineTooLong("x")],
)
def test_a_provider_failure_becomes_not_sent_without_the_address_or_the_link(failure):
    with pytest.raises(ResetLinkNotSent) as refused:
        sender(FakePostJson(failure)).send(CONTACT, LINK, "fr")

    assert CONTACT not in str(refused.value)
    assert "secret-token-value" not in str(refused.value)
    assert refused.value.__cause__ is failure


def test_a_failure_writes_no_log_line_with_the_address_or_the_link(caplog):
    caplog.set_level(logging.DEBUG)

    with pytest.raises(ResetLinkNotSent):
        sender(FakePostJson(TimeoutError())).send(CONTACT, LINK, "fr")

    logged = " ".join(record.getMessage() for record in caplog.records)
    assert CONTACT not in logged
    assert "secret-token-value" not in logged
