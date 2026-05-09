from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken

from django.contrib.auth import get_user_model,authenticate
from django.contrib.auth.hashers import check_password
from django.utils.timezone import now
from django.db import transaction

from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes, OpenApiResponse, OpenApiExample
from rest_framework import serializers as drf_serializers

from uuid import uuid4

from accounts.models import OTP,UserPasswordChangeToken
from accounts.utils import *
from .serializers import BusinessRegisterSerializer, LoginSerializer, BusinessAdminEmptySerializer


User = get_user_model()

from business.models import Business


# Utility to create JWT token
def get_tokens_for_user(user, business):
    refresh = RefreshToken.for_user(user)

    # Add custom claims securely
    refresh["business_pk"] = str(business.pk)
    refresh["user_pk"] = str(user.pk)

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


@extend_schema(
    summary="Business Admin Registration",
    description="Register a new business admin and create an associated business.",
    request=BusinessRegisterSerializer,
    responses={
        201: OpenApiResponse(description="Business registered successfully"),
        400: OpenApiResponse(description="Validation error")
    },
    tags=["Business Admin Auth"],
    examples=[
        OpenApiExample(
            'BusinessRegisterRequest',
            summary='Example business registration request',
            value={
                "name": "Ahmed",
                "phone": "+201234567890",
                "email": "ahmed@example.com",
                "password": "Secret123!",
                "confirm_password": "Secret123!",
                "business_title": "Ahmed Bakery",
                "business_description": "Local bakery"
            },
            request_only=True,
        ),
        OpenApiExample(
            'BusinessRegisterResponse',
            summary='Successful registration response',
            value={
                "token": "<jwt>",
                "refresh_token": "<refresh>",
                "user": {"name": "Ahmed", "phone": "+201234567890", "pk": 1},
                "business": {"title": "Ahmed Bakery", "description": "Local bakery", "pk": 1, "slug": "ahmed-bakery"}
            },
            response_only=True,
            status_codes=["201"],
        ),
    ]
)
class RegisterView(APIView):
    serializer_class = BusinessRegisterSerializer

    @transaction.atomic
    def post(self, request):
        serializer = BusinessRegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = User.objects.create_user(
                name=serializer.validated_data["name"],
                phone=serializer.validated_data["phone"],
                email=serializer.validated_data["email"],
                password=serializer.validated_data["password"],
            )
            business = Business.objects.create(
                owner=user,
                title=serializer.validated_data["business_title"],
                description=serializer.validated_data["business_description"],
            )

            tokens = get_tokens_for_user(user, business)
            return Response(
                {
                    "token": tokens["access"],
                    "refresh_token": tokens["refresh"],
                    "user": {"name": user.name, "phone": user.phone, "pk": user.pk},
                    "business": {
                        "title": business.title,
                        "description": business.description,
                        "pk": business.pk,
                        "slug": business.slug,
                    }
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    @extend_schema(
        summary="Business Admin Login",
        request=LoginSerializer,
        responses={
            200: OpenApiResponse(description="Login successful with tokens and business info"),
            401: OpenApiResponse(description="Invalid credentials")
        },
        tags=["Business Admin Auth"],
        examples=[
            OpenApiExample(
                'BusinessLoginRequest',
                summary='Login request example',
                value={"phone": "+201234567890", "password": "Secret123!"},
                request_only=True,
            ),
            OpenApiExample(
                'BusinessLoginResponse',
                summary='Successful login response',
                value={
                    "token": "<jwt>",
                    "refresh_token": "<refresh>",
                    "user": {"name": "Ahmed", "phone": "+201234567890"},
                    "business": {"title": "Ahmed Bakery", "description": "Local bakery", "pk": 1}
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
                tokens = get_tokens_for_user(user, user.business)
                return Response(
                    {
                        "token": tokens["access"],
                        "refresh_token": tokens["refresh"],
                        "user": {"name": user.name, "phone": user.phone},
                        "business":{
                            "title":user.business.title,
                            "description":user.business.description,
                            "pk":user.business.pk,
                            
                        }
                    },
                    status=status.HTTP_200_OK,
                )
            return Response(
                {"detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RequestOTPView(APIView):
    serializer_class = BusinessAdminEmptySerializer

    def post(self, request):
        phone_number = request.data.get("phone_number")
        if not phone_number:
            return Response(
                {"error": "Phone number is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        otp_entry = OTP.objects.filter(phone_number=phone_number).first()
        if not otp_entry:
            otp_entry = OTP(phone_number=phone_number)

        created = not otp_entry.hashed_otp
        if not created and not can_request_otp(otp_entry.last_requested):
            return Response(
                {"error": "You can request a new OTP after 1 minute."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        otp = generate_otp()
        salt = str(uuid4())
        hashed_otp = hash_otp(otp, salt)
        otp_entry.hashed_otp = hashed_otp
        otp_entry.salt = salt
        otp_entry.created_at = now()
        otp_entry.attempts = 0
        otp_entry.last_requested = now()
        otp_entry.save()
        print("-" * 20)
        print(f"OTP for {phone_number}: {otp}")  # Simulating OTP sending to terminal
        print("-" * 20)

        return Response(
            {"message": "OTP sent successfully."}, status=status.HTTP_200_OK
        )


class VerifyOTPView(APIView):
    serializer_class = BusinessAdminEmptySerializer

    def post(self, request):
        phone_number = request.data.get("phone_number")
        otp = request.data.get("otp")

        if not phone_number or not otp:
            return Response(
                {"error": "Phone number and OTP are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            otp_entry = OTP.objects.get(phone_number=phone_number)
        except OTP.DoesNotExist:
            return Response(
                {"error": "Invalid OTP"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not otp_entry.is_valid():
            otp_entry.delete()
            return Response(
                {"error": "OTP has expired."}, status=status.HTTP_400_BAD_REQUEST
            )

        hashed_otp = hash_otp(otp, otp_entry.salt)
        if otp_entry.hashed_otp != hashed_otp:
            otp_entry.increment_attempts()
            if otp_entry.attempts >= 6:
                otp_entry.delete()
                return Response(
                    {"error": "Too many invalid attempts. OTP deleted."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response(
                {"error": "Invalid OTP."}, status=status.HTTP_400_BAD_REQUEST
            )

        otp_entry.delete()  # OTP verified successfully

        # get user and return new tokens
        user = User.objects.get(phone=phone_number)
        token = UserPasswordChangeToken.objects.create(user=user)

        return Response(
            {
                "message": "OTP verified successfully.",
                "token": str(token.token),
            },
            status=status.HTTP_200_OK,
        )

class ChangePasswordView(APIView):
    @extend_schema(
        summary="Reset employee password",
        description="Reset password using a valid change token acquired from OTP verification.",
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "token": {"type": "string", "format": "uuid"},
                    "new_password": {"type": "string", "minLength": 8, "maxLength": 100},
                    "confirm_new_password": {"type": "string"}
                },
                "required": ["token", "new_password", "confirm_new_password"]
            }
        },
        responses={
            200: OpenApiResponse(description="Password changed successfully"),
            400: OpenApiResponse(description="Invalid token, mismatch, or weak password")
        },
        tags=["Business Admin Auth"]
    )
    def post(self, request):
        token = request.data.get("token")
        new_password = request.data.get("new_password")
        confirm_password = request.data.get("confirm_new_password")

        if not token or not new_password or not confirm_password:
            return Response(
                {"error": "new password, and confirmation are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if token is valid
        try:
            user_password_change_token = UserPasswordChangeToken.objects.get(token=token)
        except UserPasswordChangeToken.DoesNotExist:
            return Response({"error": "Invalid token."}, status=status.HTTP_400_BAD_REQUEST)

        if new_password != confirm_password:
            return Response({"error": "New passwords do not match."}, status=status.HTTP_400_BAD_REQUEST)

        if len(new_password) < 8:
            return Response({"error": "Password must be at least 8 characters long."}, status=status.HTTP_400_BAD_REQUEST)

        if len(new_password) > 100:
            return Response({"error": "Password must be at maximum 100 characters long."}, status=status.HTTP_400_BAD_REQUEST)


        # Change password
        user_password_change_token.user.set_password(new_password)
        user_password_change_token.user.save()
        # delete user change token
        user_password_change_token.delete()

        return Response({"message": "Password changed successfully."}, status=status.HTTP_200_OK)

