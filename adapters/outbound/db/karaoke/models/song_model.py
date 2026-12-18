import uuid

from django.db import models

from adapters.outbound.db.karaoke.models.event_model import EventModel
from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel


class SongModel(models.Model):
    """A song in an event's playlist. The unique triple is the duplicate guard, in the database."""

    PROVIDER_CHOICES = [("youtube", "YouTube"), ("spotify", "Spotify")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(EventModel, on_delete=models.CASCADE, related_name="songs")
    owner = models.ForeignKey(ParticipantModel, on_delete=models.CASCADE, related_name="songs")
    provider = models.CharField(max_length=16, choices=PROVIDER_CHOICES)
    external_id = models.CharField(max_length=64)
    url = models.CharField(max_length=500)
    title = models.CharField(max_length=300)
    duration_seconds = models.PositiveIntegerField()
    added_at = models.DateTimeField()

    class Meta:
        ordering = ["added_at", "id"]
        indexes = [models.Index(fields=["event", "added_at"], name="song_event_added_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=["event", "provider", "external_id"], name="unique_song_per_event"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.provider})"
