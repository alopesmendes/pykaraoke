"""The words of the password reset email, in French and Japanese.

Same rule as the verification email: the wording lives here, not in gettext catalogues, because
no `.mo` files are compiled yet.
"""

from adapters.outbound.external.verification_message_text import DEFAULT_LANGUAGE, SITE, EmailText
from domain.karaoke.rules.password_reset_rules import RESET_LIFETIME

MINUTES = int(RESET_LIFETIME.total_seconds() // 60)

_EMAILS = {
    "fr": (
        "{site} : réinitialisation de votre mot de passe",
        "Pour choisir un nouveau mot de passe {site}, ouvrez ce lien :\n\n{link}\n\n"
        "Il est valable {minutes} minutes et ne peut être utilisé qu'une fois. "
        "Si vous n'avez pas fait cette demande, ignorez ce message.",
    ),
    "ja": (
        "{site}：パスワードの再設定",
        "{site}の新しいパスワードを設定するには、次のリンクを開いてください：\n\n{link}\n\n"
        "{minutes}分間有効で、一度だけ使えます。心当たりがない場合は、このメールを無視してください。",
    ),
}


def reset_email_text(link: str, language: str) -> EmailText:
    # "ja-JP" and "JA" both mean "ja". An unknown language gets French.
    subject, body = _EMAILS.get(language.split("-")[0].lower(), _EMAILS[DEFAULT_LANGUAGE])
    values = {"site": SITE, "link": link, "minutes": MINUTES}
    return EmailText(subject=subject.format(**values), body=body.format(**values))
