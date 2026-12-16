from django.db import models

from adapters.outbound.db.karaoke.models.event_model import EventModel
from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel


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
