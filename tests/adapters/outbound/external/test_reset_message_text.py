from adapters.outbound.external.reset_message_text import reset_email_text

LINK = "https://karaoke.example/reset-password.html#token=abc_DEF-123"


def test_the_french_email_carries_the_link_and_the_lifetime():
    text = reset_email_text(LINK, "fr")

    assert text.subject == "pykaraoke : réinitialisation de votre mot de passe"
    assert LINK in text.body
    assert "30 minutes" in text.body


def test_the_japanese_email_carries_the_link_and_the_lifetime():
    text = reset_email_text(LINK, "ja")

    assert text.subject == "pykaraoke：パスワードの再設定"
    assert LINK in text.body
    assert "30分" in text.body


def test_an_unknown_language_gets_french():
    assert reset_email_text(LINK, "de") == reset_email_text(LINK, "fr")


def test_a_regional_tag_still_picks_the_language():
    assert reset_email_text(LINK, "ja-JP") == reset_email_text(LINK, "ja")
