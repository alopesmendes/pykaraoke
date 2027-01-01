from abc import ABC, abstractmethod


class PasswordResetLinkSender(ABC):
    @abstractmethod
    def send(self, email: str, link: str, language: str) -> None:
        """Send the reset link to the email, in the language ("fr" or "ja").

        Raise ResetLinkNotSent if the provider does not take it. The error never holds the
        address or the link.
        """
