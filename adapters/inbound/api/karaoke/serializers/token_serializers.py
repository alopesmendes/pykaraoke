from typing import Any

from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from adapters.inbound.api.karaoke.authentication import refuse_out_of_date_token


class CurrentTokenRefreshSerializer(TokenRefreshSerializer):
    """A refresh token from before a role change cannot renew itself."""

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        claims = RefreshToken(attrs["refresh"])
        refuse_out_of_date_token(claims.get("sub"), claims)
        return super().validate(attrs)
