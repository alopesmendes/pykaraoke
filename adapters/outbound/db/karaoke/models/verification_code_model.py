from django.db import models

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel


class VerificationCodeModel(models.Model):
    participant = models.ForeignKey(
        ParticipantModel, on_delete=models.CASCADE, related_name="verification_codes"
    )
    channel = models.CharField(max_length=8, choices=[("email", "Email"), ("sms", "SMS")])
    code_hash = models.CharField(max_length=128)
    sent_at = models.DateTimeField()
    failed_tries = models.PositiveSmallIntegerField(default=0)

    class Meta:
        indexes = [
            models.Index(fields=["participant", "sent_at"], name="verification_person_send_idx")
        ]

    def __str__(self) -> str:
        return f"{self.channel} code for {self.participant}"
