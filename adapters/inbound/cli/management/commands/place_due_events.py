from django.core.management.base import BaseCommand
from django.utils import timezone

from application.karaoke.commands.events.place_due_events_command import PlaceDueEventsCommand
from application.karaoke.commands.guests.delete_finished_guests_command import (
    DeleteFinishedGuestsCommand,
)
from pykaraoke.composition import events_composition, guests_composition


class Command(BaseCommand):
    help = (
        "Place the waiting participants of every event whose sign-up deadline has passed, then "
        "delete the guests whose latest event is over. This is the run a scheduler calls."
    )

    def handle(self, *_args, **_options) -> None:
        now = timezone.now()
        events_composition.place_due_events(PlaceDueEventsCommand(now=now))
        removed = guests_composition.delete_finished_guests(DeleteFinishedGuestsCommand(now=now))
        self.stdout.write(f"{removed} finished guest(s) deleted.")
