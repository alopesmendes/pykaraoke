import uuid

from django.contrib.auth import get_user_model
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from application.karaoke.ports.security.token_issuer import TokenIssuer, TokenPair


class TokenIssuerImpl(TokenIssuer):
    def issue(self, participant_id: uuid.UUID) -> TokenPair:
        user = get_user_model().objects.get(username=str(participant_id))
        refresh = RefreshToken.for_user(user)
        return TokenPair(access_token=str(refresh.access_token), refresh_token=str(refresh))

    def revoke_all(self, participant_id: uuid.UUID) -> None:
        outstanding = OutstandingToken.objects.filter(user__username=str(participant_id))
        for token in outstanding:
            BlacklistedToken.objects.get_or_create(token=token)
