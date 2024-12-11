from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken

from django.contrib.auth import get_user_model,authenticate
from django.contrib.auth.hashers import check_password
from django.utils.timezone import now
from django.db import transaction

from uuid import uuid4

from accounts.models import OTP,UserPasswordChangeToken
from accounts.utils import *
from .serializers import BusinessRegisterSerializer, LoginSerializer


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


class RegisterView(APIView):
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
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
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

