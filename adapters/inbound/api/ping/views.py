from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.guards import api_docs_only
from adapters.inbound.api.ping.serializers import PingSerializer


class PingView(APIView):
    """Temporary endpoint so the OpenAPI schema has a path. Remove with the first real endpoint."""

    permission_classes = [AllowAny]

    @extend_schema(responses=PingSerializer)
    def get(self, _request: Request) -> Response:
        return Response({"status": "pong"})


ping = api_docs_only(PingView.as_view())
