import uuid

from django.db import models

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel


class PasswordResetTokenModel(models.Model):
    """A one-time reset link. Only the SHA-256 of its token is stored, never the token."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participant = models.ForeignKey(
        ParticipantModel, on_delete=models.CASCADE, related_name="reset_tokens"
    )
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"reset link of {self.participant}"
