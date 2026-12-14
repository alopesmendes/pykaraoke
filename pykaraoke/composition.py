from application.karaoke import services
from application.karaoke.interfaces import TokenPair
from infrastructure.db.karaoke.repositories import DjangoParticipantRepository
from infrastructure.security.hasher import DjangoPasswordHasher
from infrastructure.security.tokens import SimpleJwtTokenIssuer


def sign_up(*, fullname: str, pseudo: str, password: str) -> services.SignUpResult:
    return services.sign_up(
        DjangoParticipantRepository(),
        DjangoPasswordHasher(),
        SimpleJwtTokenIssuer(),
        fullname=fullname,
        pseudo=pseudo,
        password=password,
    )


def sign_in(*, pseudo: str, password: str) -> TokenPair:
    return services.sign_in(
        DjangoParticipantRepository(),
        DjangoPasswordHasher(),
        SimpleJwtTokenIssuer(),
        pseudo=pseudo,
        password=password,
    )
