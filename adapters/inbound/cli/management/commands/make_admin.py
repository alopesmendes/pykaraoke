from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from application.karaoke.commands.accounts.make_admin_command import MakeAdminCommand
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from pykaraoke.composition import accounts_composition


class Command(BaseCommand):
    help = "Give a participant the admin role, by pseudo. Case does not matter."

    def add_arguments(self, parser) -> None:
        parser.add_argument("pseudo", help="The participant's pseudo")

    def handle(self, *_args, pseudo: str, **_options) -> None:
        try:
            accounts_composition.make_admin(MakeAdminCommand(pseudo=pseudo, now=timezone.now()))
        except ParticipantNotFound as exc:
            raise CommandError(f"No participant has the pseudo {pseudo!r}.") from exc
        self.stdout.write(f"{pseudo} is now an admin.")
