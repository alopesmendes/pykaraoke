from enum import StrEnum


class VerificationChannel(StrEnum):
    """Where a code is sent. The value is what is stored and what the API accepts."""

    EMAIL = "email"
    SMS = "sms"
