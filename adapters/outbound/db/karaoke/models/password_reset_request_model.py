import uuid

from django.db import models

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from domain.karaoke.entities.participant_entity import PSEUDO_MAX_LENGTH
from domain.karaoke.rules.verification_rules import EMAIL_MAX_LENGTH


class PasswordResetRequestModel(models.Model):
    """A pending reset request. Deleted when the admin accepts or refuses it."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # One pending request per account: a new request replaces the old one.
    participant = models.OneToOneField(
        ParticipantModel, on_delete=models.CASCADE, related_name="reset_request"
    )
    pseudo = models.CharField(max_length=PSEUDO_MAX_LENGTH)
    email = models.CharField(max_length=EMAIL_MAX_LENGTH)
    created_at = models.DateTimeField()

    def __str__(self) -> str:
        return f"reset request of {self.pseudo}"
