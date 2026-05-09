from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import RegisterSerializer, LoginSerializer
from .api_utils import validation_error_response, error_response
from django.utils.translation import gettext as _
from django.contrib.auth import authenticate
from django.db import transaction


# Utility to create JWT token
def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


class RegisterView(APIView):
    @extend_schema(
        summary="User Registration",
        description="Register a new user and create an associated lead profile.",
        request=RegisterSerializer,
        responses={
            201: OpenApiResponse(description="User registered successfully"),
            400: OpenApiResponse(description="Validation error")
        },
        tags=["Client Auth"],
        examples=[
            OpenApiExample(
                'RegisterRequest',
                summary='Example registration request',
                value={
                    "name": "Ahmed",
                    "phone": "+201234567890",
                    "password": "Secret123!",
                    "confirm_password": "Secret123!"
                },
                request_only=True,
            ),
            OpenApiExample(
                'RegisterResponse',
                summary='Successful registration response',
                value={
                    "token": "<jwt>",
                    "refresh_token": "<refresh>",
                    "user": {"name": "Ahmed", "phone": "+201234567890"}
                },
                response_only=True,
                status_codes=["201"],
            ),
        ],
    )
    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user, lead = serializer.save()
            tokens = get_tokens_for_user(user)
            return Response(
                {
                    "token": tokens["access"],
                    "refresh_token": tokens["refresh"],
                    "user": {"name": user.name, "phone": user.phone},
                },
                status=status.HTTP_201_CREATED,
            )
        return validation_error_response(serializer.errors)


class LoginView(APIView):
    @extend_schema(
        summary="User Login",
        description="Authenticate a user and return JWT tokens.",
        request=LoginSerializer,
        responses={
            200: OpenApiResponse(description="Login successful"),
            401: OpenApiResponse(description="Invalid credentials"),
            400: OpenApiResponse(description="Validation error")
        },
        tags=["Client Auth"],
        examples=[
            OpenApiExample(
                'LoginRequest',
                summary='Example login request',
                value={"phone": "+201234567890", "password": "Secret123!"},
                request_only=True,
            ),
            OpenApiExample(
                'LoginResponse',
                summary='Successful login response',
                value={
                    "token": "<jwt>",
                    "refresh_token": "<refresh>",
                    "user": {"name": "Ahmed", "phone": "+201234567890"}
                },
                response_only=True,
                status_codes=["200"],
            ),
        ],
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            phone = serializer.validated_data["phone"]
            password = serializer.validated_data["password"]
            user = authenticate(username=phone, password=password)
            if user:
                tokens = get_tokens_for_user(user)
                return Response(
                    {
                        "token": tokens["access"],
                        "refresh_token": tokens["refresh"],
                        "user": {"name": user.name, "phone": user.phone},
                    },
                    status=status.HTTP_200_OK,
                )
            return error_response({"non_field_errors": [_("Invalid credentials")]}, message=_("Invalid credentials"), status_code=status.HTTP_401_UNAUTHORIZED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
