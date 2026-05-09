from rest_framework import serializers
from typing import Optional
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate
from marketing.models import *
from business.models import Business
from shop.models import ClientShippingAddress, Order
from django.db import transaction
from django.utils.translation import gettext_lazy as _

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["name", "phone", "password", "confirm_password"]
        extra_kwargs = {"password": {"write_only": True}}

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
        return data

    def save(self):
        validated_data = self.validated_data
        validated_data.pop("confirm_password")
        user = User.objects.create_user(
            phone=validated_data["phone"], password=validated_data["password"]
        )
        try:
            lead = Lead.objects.get(phone_number=validated_data["phone"])
            lead.user = user
            lead.save()
        except Lead.DoesNotExist:
            lead = Lead.objects.create(phone_number=validated_data["phone"], user=user)
        return user, lead


class LoginSerializer(serializers.Serializer):
    class Meta:
        ref_name = "ClientLogin"
    phone = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        user = authenticate(phone=data["phone"], password=data["password"])
        if not user:
            raise serializers.ValidationError("Invalid phone or password.")
        return data


class BusinessLeadPointSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()

    def get_logo_url(self, obj) -> Optional[str]:
        if obj.logo:
            return obj.logo.url
        return None

    class Meta:
        model = Business
        fields = ["pk","title","slug", "logo_url"]


class LeadPointSerializer(serializers.ModelSerializer):
    business = BusinessLeadPointSerializer()  # To return the business title

    class Meta:
        model = LeadPoints
        fields = ["pk", "business", "points"]


class BusinessPointGiftsSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    def get_image_url(self, obj):
        if obj.image:
            return obj.image.url
        return None
    def get_image_url(self, obj) -> Optional[str]:
        if obj.image:
            return obj.image.url
        return None
    class Meta:
        model = BusinessPointGifts
        fields = ["pk","title", "description", "points_count", "image_url"]
        ref_name = "ClientBusinessPointGifts"


class VoucherSerializer(serializers.ModelSerializer):
    gift = BusinessPointGiftsSerializer()

    class Meta:
        model = Voucher
        fields = ["pk","redeem_code", "valid_from", "valid_to", "gift"]


class ClientShippingAddressSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)

    class Meta:
        model = ClientShippingAddress
        fields = ["id", "address", "created_at", "last_use_at"]
        read_only_fields = ["id", "created_at", "last_use_at"]


class OrderSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)
    address = ClientShippingAddressSerializer(read_only=True)
    total_price = serializers.SerializerMethodField()

    def get_total_price(self, obj):
        return str(obj.total_price)

    class Meta:
        model = Order
        fields = ["id", "order_type", "branch", "client", "order_details", "cost_details", "total_price", "created_at", "address", "status", "notes"]
        read_only_fields = ["id", "created_at", "client"]


class OrderItemSerializer(serializers.Serializer):
    branch_product_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, default=1)


class OrderCreateSerializer(serializers.Serializer):
    branch_pk = serializers.UUIDField()
    items = OrderItemSerializer(many=True)
    order_type = serializers.ChoiceField(choices=(('delivery', 'Delivery'), ('pickup', 'Pickup')), default='pickup')
    total_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    shipping_address = serializers.JSONField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError(_("Items list cannot be empty"))
        return value
