from django.core.management.base import BaseCommand, CommandError

from adapters.outbound.db.karaoke.repositories.django_participant_repository import (
    DjangoParticipantRepository,
)


class Command(BaseCommand):
    help = "Give a participant the admin role, by pseudo. Case does not matter."

    def add_arguments(self, parser) -> None:
        parser.add_argument("pseudo", help="The participant's pseudo")

    def handle(self, *_args, pseudo: str, **_options) -> None:
        if not DjangoParticipantRepository.grant_staff(pseudo):
            raise CommandError(f"No participant has the pseudo {pseudo!r}.")
        self.stdout.write(f"{pseudo} is now an admin.")
