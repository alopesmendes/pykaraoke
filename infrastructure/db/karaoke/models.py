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


class BanModel(models.Model):
    """A ban on a participant. A null event is a global ban, otherwise one event only."""

    participant = models.ForeignKey(ParticipantModel, on_delete=models.CASCADE, related_name="bans")
    event = models.ForeignKey(
        EventModel, on_delete=models.CASCADE, null=True, blank=True, related_name="bans"
    )
    created_at = models.DateTimeField()

    class Meta:
        constraints = [
            # NULLs never clash in a plain unique constraint, so a global ban needs its own rule.
            models.UniqueConstraint(
                fields=["participant"],
                condition=models.Q(event__isnull=True),
                name="unique_global_ban",
            ),
            models.UniqueConstraint(
                fields=["participant", "event"],
                condition=models.Q(event__isnull=False),
                name="unique_event_ban",
            ),
        ]

    def __str__(self) -> str:
        scope = "global" if self.event_id is None else "one event"
        return f"ban ({scope}) for {self.participant}"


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
