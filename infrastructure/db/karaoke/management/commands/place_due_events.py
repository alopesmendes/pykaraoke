from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from application.karaoke.services import place_due_events
from infrastructure.db.karaoke.repositories import (
    DjangoEventRepository,
    DjangoParticipationRepository,
)


class Command(BaseCommand):
    help = "Place the waiting participants of every event whose sign-up deadline has passed."

    def handle(self, *args, **options) -> None:
        with transaction.atomic():
            place_due_events(
                DjangoEventRepository(),
                DjangoParticipationRepository(),
                now=timezone.now(),
            )
