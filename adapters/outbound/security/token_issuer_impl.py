import uuid

from django.contrib.auth import get_user_model
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from application.karaoke.ports.security.token_issuer import TokenIssuer, TokenPair


class TokenIssuerImpl(TokenIssuer):
    def issue(self, participant_id: uuid.UUID) -> TokenPair:
        user = get_user_model().objects.get(username=str(participant_id))
        person = ParticipantModel.objects.get(id=participant_id)
        refresh = RefreshToken.for_user(user)
        # The access token copies these claims from the refresh token when it is made below.
        refresh["role"] = person.role
        refresh["token_version"] = person.token_version
        return TokenPair(access_token=str(refresh.access_token), refresh_token=str(refresh))

    def revoke_all(self, participant_id: uuid.UUID) -> None:
        outstanding = OutstandingToken.objects.filter(user__username=str(participant_id))
        for token in outstanding:
            BlacklistedToken.objects.get_or_create(token=token)
