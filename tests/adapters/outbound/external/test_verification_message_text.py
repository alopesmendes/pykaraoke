import pytest

from adapters.outbound.external.verification_message_text import email_text

CODE = "123456"


@pytest.mark.parametrize("language", ["fr", "ja"])
def test_the_email_holds_the_code_and_the_lifetime(language):
    text = email_text(CODE, language)

    assert CODE in text.body
    assert "10" in text.body
    assert "pykaraoke" in text.subject
    assert CODE not in text.subject


@pytest.mark.parametrize("language", ["ja-JP", "JA", "ja-jp"])
def test_a_regional_or_upper_case_tag_means_the_same_language(language):
    assert email_text(CODE, language) == email_text(CODE, "ja")


@pytest.mark.parametrize("language", ["de", "", "xx-YY", "{code}"])
def test_an_unknown_language_gets_french(language):
    assert email_text(CODE, language) == email_text(CODE, "fr")


def test_the_two_languages_differ():
    assert email_text(CODE, "fr") != email_text(CODE, "ja")
