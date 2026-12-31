import logging

import pytest

from adapters.outbound.external.off_reset_link_sender_impl import OffResetLinkSenderImpl
from domain.karaoke.exceptions.password_reset_exceptions import ResetLinkUnavailable

LINK = "https://karaoke.example/reset-password.html#token=secret-token-value"


def test_with_reset_emails_off_nothing_is_sent_and_the_admin_is_told(caplog, mailoutbox):
    caplog.set_level(logging.DEBUG)

    with pytest.raises(ResetLinkUnavailable):
        OffResetLinkSenderImpl().send("marie@example.com", LINK, "fr")

    assert mailoutbox == []
    assert caplog.records == []
