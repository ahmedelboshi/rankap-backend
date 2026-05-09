from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate
from marketing.models import *
from business.models import Business
from django.utils.translation import gettext_lazy as _

User = get_user_model()



class BusinessRegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=50)
    phone = serializers.CharField(max_length=20)
    email = serializers.EmailField()
    password = serializers.CharField()
    confirm_password = serializers.CharField()
    business_title = serializers.CharField()
    business_description = serializers.CharField()
    # business_logo = serializers.ImageField()


    def validate(self, data):
        if data["password"] != data["confirm_password"]:
            raise serializers.ValidationError(
                {"password": _("Passwords do not match.")}
            )

        # check if phone number exist
        if User.objects.filter(phone=data["phone"]).exists():
            raise serializers.ValidationError(
                {"phone": _("Phone number already exists.")}
            )
        if Business.objects.filter(title=data["business_title"]).exists():
            raise serializers.ValidationError(
                {"business_title": _("Business title already exists.")}
            )
        return data


class LoginSerializer(serializers.Serializer):
    class Meta:
        ref_name = "BusinessLogin"
    phone = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        user = authenticate(phone=data["phone"], password=data["password"])
        if not user:
            raise serializers.ValidationError("Invalid phone or password.")
        return data
    

# Business Points Gifts
class GiftCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessPointGifts
        fields = ["title","description","points_count","image","active"]

class GiftUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessPointGifts
        fields = ["title","description","points_count","active"]

class PointRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PointsRequest
        fields = ["valid_from","valid_to","points","comment"]


class BusinessAdminEmptySerializer(serializers.Serializer):
    class Meta:
        ref_name = "BusinessAdminEmpty"