from django.core.management.base import BaseCommand
from django.utils import timezone

from application.karaoke.commands.guests.delete_finished_guests_command import (
    DeleteFinishedGuestsCommand,
)
from pykaraoke.composition import guests_composition


class Command(BaseCommand):
    help = "Delete the guests whose latest event is over. Run it on a schedule."

    def handle(self, *_args, **_options) -> None:
        removed = guests_composition.delete_finished_guests(
            DeleteFinishedGuestsCommand(now=timezone.now())
        )
        self.stdout.write(f"{removed} finished guest(s) deleted.")
