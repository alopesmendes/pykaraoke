from django.core.management.base import BaseCommand
from django.utils import timezone

from application.karaoke.use_cases.events.place_due_events_use_case import PlaceDueEventsCommand
from pykaraoke import composition


class Command(BaseCommand):
    help = "Place the waiting participants of every event whose sign-up deadline has passed."

    def handle(self, *_args, **_options) -> None:
        composition.place_due_events(PlaceDueEventsCommand(now=timezone.now()))
