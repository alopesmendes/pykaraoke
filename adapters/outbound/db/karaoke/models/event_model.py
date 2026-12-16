import uuid

from django.db import models


class EventModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=120)
    place = models.CharField(max_length=120)
    starts_at = models.DateTimeField(db_index=True)
    capacity = models.PositiveSmallIntegerField()
    signup_deadline = models.DateTimeField()
    duration_minutes = models.PositiveSmallIntegerField(default=180)

    class Meta:
        ordering = ["starts_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(capacity__gte=1), name="event_capacity_min"),
            models.CheckConstraint(
                condition=models.Q(duration_minutes__gte=1), name="event_duration_min"
            ),
        ]

    def __str__(self) -> str:
        return self.title
