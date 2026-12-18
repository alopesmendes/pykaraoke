from application.karaoke.ports.security.password_hasher import PasswordHasher


class FakePasswordHasher(PasswordHasher):
    def __init__(self):
        self.calls: list[str] = []

    def hash(self, password: str) -> str:
        self.calls.append("hash")
        return f"hashed:{password}"

    def verify(self, password: str, password_hash: str) -> bool:
        self.calls.append("verify")
        return password_hash == f"hashed:{password}"
