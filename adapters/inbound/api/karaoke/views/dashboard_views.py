"""Admin: the counts shown above the user list."""

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import AdminJWTAuthentication
from adapters.inbound.api.karaoke.mappers.dashboard_mapper import to_dashboard_response
from adapters.inbound.api.karaoke.permissions import IsAdminOr404
from adapters.inbound.api.karaoke.serializers.common_serializers import ErrorSerializer
from adapters.inbound.api.karaoke.serializers.dashboard_serializers import DashboardSerializer
from adapters.inbound.api.karaoke.views.common_views import NO_STORE
from application.karaoke.queries.users.get_dashboard_query import GetDashboardQuery
from pykaraoke.composition import dashboard_composition


class AdminDashboardView(APIView):
    """Admin: how many users, events, sign-ups per status and bans there are."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_dashboard",
        responses={200: DashboardSerializer, 404: ErrorSerializer},
    )
    def get(self, _request: Request) -> Response:
        dashboard = dashboard_composition.get_dashboard(GetDashboardQuery(now=timezone.now()))
        return Response(to_dashboard_response(dashboard).to_json(), headers=NO_STORE)
