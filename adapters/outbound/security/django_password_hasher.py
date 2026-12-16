from django.contrib.auth.hashers import check_password, make_password

from application.karaoke.ports.security.password_hasher import PasswordHasher


class DjangoPasswordHasher(PasswordHasher):
    @classmethod
    def hash(cls, password: str) -> str:
        return make_password(password)

    @classmethod
    def verify(cls, password: str, password_hash: str) -> bool:
        return check_password(password, password_hash)
