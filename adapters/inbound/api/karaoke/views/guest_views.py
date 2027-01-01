"""Guest endpoints: the sheet import, by the admin or by the sheet's script."""

from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import (
    AdminJWTAuthentication,
    SyncTokenAuthentication,
)
from adapters.inbound.api.karaoke.mappers.guest_mapper import to_guest_import_response
from adapters.inbound.api.karaoke.parsers.guest_csv_parser import InvalidGuestCsv, parse_guest_csv
from adapters.inbound.api.karaoke.permissions import IsAdminOrSyncOr404
from adapters.inbound.api.karaoke.serializers.common_serializers import CodedErrorSerializer
from adapters.inbound.api.karaoke.serializers.guest_serializers import (
    GuestImportReportSerializer,
    GuestImportRequestSerializer,
    GuestImportRowsRequestSerializer,
)
from adapters.inbound.api.karaoke.views.common_views import NO_STORE
from application.karaoke.commands.guests.guest_import_row import GuestImportRow
from application.karaoke.commands.guests.import_guests_command import ImportGuestsCommand
from pykaraoke.composition import guests_composition


class GuestImportView(APIView):
    """Admin: import the sign-up sheet of one evening. Answers with a report per row."""

    # The admin front uses a JWT; the sheet's script pushes rows with the sync token (#87).
    authentication_classes = [AdminJWTAuthentication, SyncTokenAuthentication]
    permission_classes = [IsAdminOrSyncOr404]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    @extend_schema(
        operation_id="karaoke_admin_guests_import",
        request=GuestImportRequestSerializer,
        responses={
            200: GuestImportReportSerializer,
            400: CodedErrorSerializer,
            404: CodedErrorSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        replace = False
        if request.content_type.startswith("application/json"):
            # A row list, as the sheet's script posts it. Its `line` is the row's position, from 1.
            serializer = GuestImportRowsRequestSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            event_date = serializer.validated_data["event_date"]
            replace = serializer.validated_data["replace"]
            rows = tuple(
                GuestImportRow(line=position, **row)
                for position, row in enumerate(serializer.validated_data["rows"], start=1)
            )
        else:
            serializer = GuestImportRequestSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            event_date = serializer.validated_data["event_date"]
            try:
                rows = parse_guest_csv(serializer.validated_data["file"].read())
            except InvalidGuestCsv:
                return Response(
                    {
                        "detail": _("The file is not a valid export of the sheet"),
                        "code": "invalid_csv",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                    headers=NO_STORE,
                )
        report = guests_composition.import_guests_from_csv(
            ImportGuestsCommand(
                event_date=event_date, rows=rows, now=timezone.now(), replace=replace
            )
        )
        return Response(to_guest_import_response(report).to_json(), headers=NO_STORE)
