from django.core.management.base import BaseCommand
from django.utils import timezone

from application.karaoke.commands.events.place_due_events_command import PlaceDueEventsCommand
from pykaraoke.composition import events_composition


class Command(BaseCommand):
    help = "Place the waiting participants of every event whose sign-up deadline has passed."

    def handle(self, *_args, **_options) -> None:
        events_composition.place_due_events(PlaceDueEventsCommand(now=timezone.now()))
