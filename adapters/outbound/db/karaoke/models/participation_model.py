import uuid

from django.db import models

from adapters.outbound.db.karaoke.models.event_model import EventModel
from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel


class ParticipationModel(models.Model):
    INTENT_CHOICES = [("going", "going"), ("not_going", "not going")]
    PLACEMENT_CHOICES = [("accepted", "accepted"), ("waiting", "waiting"), ("refused", "refused")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(EventModel, on_delete=models.CASCADE, related_name="participations")
    participant = models.ForeignKey(
        ParticipantModel, on_delete=models.CASCADE, related_name="participations"
    )
    intent = models.CharField(max_length=16, choices=INTENT_CHOICES)
    placement = models.CharField(max_length=16, choices=PLACEMENT_CHOICES)
    invites = models.PositiveSmallIntegerField(default=0)
    signed_up_at = models.DateTimeField()

    class Meta:
        ordering = ["signed_up_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["event", "participant"], name="unique_participation_per_event"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.participant} at {self.event}"
