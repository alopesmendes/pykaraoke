"""Sign-up, sign-in and guest sign-in endpoints."""

from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.mappers.account_mapper import (
    to_sign_up_response,
    to_token_pair_response,
)
from adapters.inbound.api.karaoke.serializers.account_serializers import (
    SignInRequestSerializer,
    SignUpRequestSerializer,
    SignUpResponseSerializer,
    TokenPairSerializer,
)
from adapters.inbound.api.karaoke.serializers.common_serializers import (
    CodedErrorSerializer,
    ErrorSerializer,
)
from adapters.inbound.api.karaoke.serializers.guest_serializers import GuestSignInRequestSerializer
from adapters.inbound.api.karaoke.views.common_views import NO_STORE
from application.karaoke.commands.accounts.guest_sign_in_command import GuestSignInCommand
from application.karaoke.commands.accounts.sign_in_command import SignInCommand
from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from domain.karaoke.exceptions.participant_exceptions import (
    GuestNotFound,
    InvalidCredentials,
    InvalidParticipantData,
    PseudoTaken,
)
from pykaraoke.composition import accounts_composition


class SignUpView(APIView):
    authentication_classes: list = []
    permission_classes: list = [AllowAny]

    @extend_schema(
        request=SignUpRequestSerializer,
        responses={201: SignUpResponseSerializer, 400: ErrorSerializer, 409: ErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = SignUpRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = accounts_composition.sign_up(
                SignUpCommand(**serializer.validated_data, now=timezone.now())
            )
        except InvalidParticipantData:
            return Response(
                {"detail": _("Invalid fullname, pseudo or password")},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except PseudoTaken:
            return Response(
                {"detail": _("That pseudo is already taken")},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(
            to_sign_up_response(result).to_json(), status=status.HTTP_201_CREATED, headers=NO_STORE
        )


class SignInView(APIView):
    authentication_classes: list = []
    permission_classes: list = [AllowAny]

    @extend_schema(
        request=SignInRequestSerializer,
        responses={200: TokenPairSerializer, 401: ErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = SignInRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = accounts_composition.sign_in(SignInCommand(**serializer.validated_data))
        except InvalidCredentials:
            return Response(
                {"detail": _("Invalid credentials")},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return Response(to_token_pair_response(result).to_json(), headers=NO_STORE)


class GuestSignInView(APIView):
    """A guest signs in with their pseudo only. Same answer for an unknown or a banned guest."""

    authentication_classes: list = []
    permission_classes: list = [AllowAny]

    @extend_schema(
        request=GuestSignInRequestSerializer,
        responses={200: TokenPairSerializer, 401: CodedErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = GuestSignInRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = accounts_composition.guest_sign_in(
                GuestSignInCommand(pseudo=serializer.validated_data["pseudo"])
            )
        except GuestNotFound:
            return Response(
                {
                    "detail": _("No guest has this pseudo"),
                    "code": "guest_not_found",
                },
                status=status.HTTP_401_UNAUTHORIZED,
                headers=NO_STORE,
            )
        return Response(to_token_pair_response(result).to_json(), headers=NO_STORE)
