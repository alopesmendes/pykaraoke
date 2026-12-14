import uuid

from django.db import models
from django.db.models.functions import Lower

from domain.karaoke.entities import FULLNAME_MAX_LENGTH, PSEUDO_MAX_LENGTH


class ParticipantModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fullname = models.CharField(max_length=FULLNAME_MAX_LENGTH)
    pseudo = models.CharField(max_length=PSEUDO_MAX_LENGTH)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(Lower("pseudo"), name="unique_pseudo_ci")]

    def __str__(self) -> str:
        return self.pseudo


class EventModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=120)
    place = models.CharField(max_length=120)
    starts_at = models.DateTimeField(db_index=True)
    capacity = models.PositiveSmallIntegerField()
    signup_deadline = models.DateTimeField()

    class Meta:
        ordering = ["starts_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(capacity__gte=1), name="event_capacity_min"),
        ]

    def __str__(self) -> str:
        return self.title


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
