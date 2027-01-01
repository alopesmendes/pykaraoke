"""Admin: the user list, one user, and deleting a user."""

import uuid

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import AdminJWTAuthentication
from adapters.inbound.api.karaoke.mappers.user_mapper import (
    to_user_detail_response,
    to_users_page_response,
)
from adapters.inbound.api.karaoke.permissions import IsAdminOr404, participant_id_of
from adapters.inbound.api.karaoke.serializers.common_serializers import ErrorSerializer
from adapters.inbound.api.karaoke.serializers.user_serializers import (
    UserDetailSerializer,
    UsersPageSerializer,
    UsersQuerySerializer,
)
from adapters.inbound.api.karaoke.views.common_views import NO_STORE, refusal
from application.karaoke.commands.users.delete_user_command import DeleteUserCommand
from application.karaoke.queries.users.get_user_detail_query import GetUserDetailQuery
from application.karaoke.queries.users.list_users_query import ListUsersQuery
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.exceptions.base_exceptions import KaraokeError
from domain.karaoke.rules.user_rules import UserStatusFilter
from pykaraoke.composition import users_composition


class AdminUsersView(APIView):
    """Admin: one page of users, newest first, narrowed by status for an event and by a search."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_users_list",
        parameters=[UsersQuerySerializer],
        responses={200: UsersPageSerializer, 400: ErrorSerializer, 404: ErrorSerializer},
    )
    def get(self, request: Request) -> Response:
        query = UsersQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        try:
            page = users_composition.list_users(
                ListUsersQuery(
                    page=data["page"],
                    page_size=data["page_size"],
                    status=UserStatusFilter(data["status"]) if "status" in data else None,
                    event_id=data.get("event_id"),
                    search=data["search"],
                    role=ParticipantRole(data["role"]) if "role" in data else None,
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_users_page_response(page).to_json(), headers=NO_STORE)


class AdminUserView(APIView):
    """Admin: one user with their events, and permanent deletion of a user."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_user_get",
        responses={200: UserDetailSerializer, 404: ErrorSerializer},
    )
    def get(self, _request: Request, participant_id: uuid.UUID) -> Response:
        try:
            detail = users_composition.get_user_detail(
                GetUserDetailQuery(participant_id=participant_id)
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_user_detail_response(detail).to_json(), headers=NO_STORE)

    @extend_schema(
        operation_id="karaoke_admin_user_delete",
        responses={204: None, 404: ErrorSerializer, 409: ErrorSerializer},
    )
    def delete(self, request: Request, participant_id: uuid.UUID) -> Response:
        try:
            users_composition.delete_user(
                DeleteUserCommand(
                    participant_id=participant_id, caller_id=participant_id_of(request)
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)
