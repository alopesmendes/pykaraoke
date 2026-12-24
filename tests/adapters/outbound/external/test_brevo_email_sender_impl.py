from http.client import BadStatusLine, LineTooLong
from urllib.error import URLError

import pytest

from adapters.outbound.external.brevo_email_sender_impl import (
    BREVO_SEND_URL,
    BrevoEmailSenderImpl,
)
from domain.karaoke.exceptions.verification_exceptions import CodeNotSent
from tests.fakes.gateways.fake_post_json import FakePostJson

CONTACT = "marie@example.com"
CODE = "123456"


def sender(post):
    return BrevoEmailSenderImpl(
        api_key="xkeysib-test", sender_email="noreply@example.com", post_json=post
    )


def test_the_request_goes_to_brevo_with_the_api_key():
    post = FakePostJson()

    sender(post).send(CONTACT, CODE, "fr")

    [(url, headers, _body)] = post.calls
    assert url == BREVO_SEND_URL == "https://api.brevo.com/v3/smtp/email"
    assert headers == {"api-key": "xkeysib-test", "accept": "application/json"}


def test_the_body_is_a_plain_text_email_to_one_person():
    post = FakePostJson()

    sender(post).send(CONTACT, CODE, "ja")

    [(_url, _headers, body)] = post.calls
    assert body["sender"] == {"name": "pykaraoke", "email": "noreply@example.com"}
    assert body["to"] == [{"email": CONTACT}]
    assert body["subject"] == "pykaraoke：認証コード"
    assert CODE in body["textContent"]
    assert "htmlContent" not in body


@pytest.mark.parametrize(
    "failure",
    [TimeoutError(), URLError("down"), OSError("reset"), BadStatusLine("x"), LineTooLong("x")],
)
def test_a_provider_failure_becomes_code_not_sent_without_the_contact(failure):
    with pytest.raises(CodeNotSent) as refused:
        sender(FakePostJson(failure)).send(CONTACT, CODE, "fr")

    assert CONTACT not in str(refused.value)
    assert CODE not in str(refused.value)
    assert refused.value.__cause__ is failure
