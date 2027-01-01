import uuid

from django.db import models
from django.db.models.functions import Lower

from domain.karaoke.entities.participant_entity import (
    FULLNAME_MAX_LENGTH,
    PSEUDO_MAX_LENGTH,
    ParticipantRole,
)


class ParticipantModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fullname = models.CharField(max_length=FULLNAME_MAX_LENGTH)
    pseudo = models.CharField(max_length=PSEUDO_MAX_LENGTH)
    created_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    role = models.CharField(
        max_length=16,
        choices=[(role.value, role.name.title()) for role in ParticipantRole],
        default=ParticipantRole.PARTICIPANT.value,
    )
    # Bumped when the role changes. A token carrying an older version is refused.
    token_version = models.PositiveIntegerField(default=0)
    # The reset limit: when the last request was made, when the 24-hour window opened,
    # and how many requests it holds. Mirrors ResetLimitState; no contact data.
    reset_last_requested_at = models.DateTimeField(null=True, blank=True)
    reset_window_started_at = models.DateTimeField(null=True, blank=True)
    reset_window_count = models.PositiveSmallIntegerField(default=0)

    class Meta:
        # One pseudo per role, whatever its case. A guest and a user may share one.
        constraints = [
            models.UniqueConstraint(
                Lower("pseudo"),
                name="unique_user_pseudo_ci",
                condition=~models.Q(role=ParticipantRole.GUEST.value),
            ),
            models.UniqueConstraint(
                Lower("pseudo"),
                name="unique_guest_pseudo_ci",
                condition=models.Q(role=ParticipantRole.GUEST.value),
            ),
        ]

    def __str__(self) -> str:
        return self.pseudo
