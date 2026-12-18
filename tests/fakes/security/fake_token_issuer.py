import uuid

from application.karaoke.ports.security.token_issuer import TokenIssuer, TokenPair


class FakeTokenIssuer(TokenIssuer):
    def __init__(self):
        self.revoked: list[uuid.UUID] = []

    def issue(self, participant_id: uuid.UUID) -> TokenPair:
        return TokenPair(
            access_token=f"access_token:{participant_id}",
            refresh_token=f"refresh_token:{participant_id}",
        )

    def revoke_all(self, participant_id: uuid.UUID) -> None:
        self.revoked.append(participant_id)
