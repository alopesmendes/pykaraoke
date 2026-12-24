"""The words of the verification email, in French and Japanese.

French is the default. The wording lives here and not in gettext catalogues: the project compiles
no `.mo` files yet, so a catalogue would silently fall back to the source text.
"""

from dataclasses import dataclass

from domain.karaoke.rules.verification_rules import CODE_LIFETIME

SITE = "pykaraoke"
DEFAULT_LANGUAGE = "fr"
MINUTES = int(CODE_LIFETIME.total_seconds() // 60)

_EMAILS = {
    "fr": (
        "{site} : votre code de vérification",
        "Votre code {site} : {code}\n\nIl est valable {minutes} minutes. "
        "Si vous n'avez pas créé de compte, ignorez ce message.",
    ),
    "ja": (
        "{site}：認証コード",
        "{site}の認証コード：{code}\n\n"
        "{minutes}分間有効です。心当たりがない場合は、このメールを無視してください。",
    ),
}


@dataclass(frozen=True)
class EmailText:
    subject: str
    body: str


def _pick(table: dict[str, tuple[str, str]], language: str) -> tuple[str, str]:
    # "ja-JP" and "JA" both mean "ja". An unknown language gets French.
    return table.get(language.split("-")[0].lower(), table[DEFAULT_LANGUAGE])


def email_text(code: str, language: str) -> EmailText:
    subject, body = _pick(_EMAILS, language)
    values = {"site": SITE, "code": code, "minutes": MINUTES}
    return EmailText(subject=subject.format(**values), body=body.format(**values))
