from rest_framework_simplejwt.views import TokenRefreshView

from adapters.inbound.api.karaoke.serializers.token_serializers import (
    CurrentTokenRefreshSerializer,
)


class CurrentTokenRefreshView(TokenRefreshView):
    serializer_class = CurrentTokenRefreshSerializer
