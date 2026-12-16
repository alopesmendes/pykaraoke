import uuid

from django.db import models

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.song_model import SongModel


class DuetRequestModel(models.Model):
    """Another singer asks to sing a song together. One request per singer per song."""

    STATUS_CHOICES = [("pending", "pending"), ("accepted", "accepted"), ("declined", "declined")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    song = models.ForeignKey(SongModel, on_delete=models.CASCADE, related_name="duet_requests")
    requester = models.ForeignKey(
        ParticipantModel, on_delete=models.CASCADE, related_name="duet_requests"
    )
    status = models.CharField(max_length=16, choices=STATUS_CHOICES)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["song", "requester"], name="unique_duet_per_song"),
        ]

    def __str__(self) -> str:
        return f"duet for {self.song} by {self.requester}"
