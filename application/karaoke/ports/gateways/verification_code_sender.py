from abc import ABC, abstractmethod


class VerificationCodeSender(ABC):
    """One implementation per channel. Only the email one exists for now."""

    @abstractmethod
    def send(self, contact: str, code: str, language: str) -> None:
        """Send the code to the contact, in the language ("fr" or "ja").

        Raise CodeNotSent if the code could not go out. Nothing is stored or logged.
        """
