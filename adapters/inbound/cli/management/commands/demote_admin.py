from django.core.management.base import BaseCommand, CommandError

from application.karaoke.commands.accounts.demote_admin_command import DemoteAdminCommand
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from pykaraoke.composition import accounts_composition


class Command(BaseCommand):
    help = "Take the admin role away from a participant, by pseudo. Their tokens stop working."

    def add_arguments(self, parser) -> None:
        parser.add_argument("pseudo", help="The participant's pseudo")

    def handle(self, *_args, pseudo: str, **_options) -> None:
        try:
            accounts_composition.demote_admin(DemoteAdminCommand(pseudo=pseudo))
        except ParticipantNotFound as exc:
            raise CommandError(f"No participant has the pseudo {pseudo!r}.") from exc
        self.stdout.write(f"{pseudo} is no longer an admin.")
