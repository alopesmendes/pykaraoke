"""Send a code that was issued. It runs after the code is saved, so no database lock is held."""

from application.karaoke.commands.accounts.send_code_command import SendCodeCommand
from application.karaoke.ports.gateways.verification_code_sender import VerificationCodeSender


class SendCodeUseCase:
    def __init__(self, sender: VerificationCodeSender):
        self._sender = sender

    def execute(self, command: SendCodeCommand) -> None:
        self._sender.send(command.contact, command.code, command.language)
