from django.forms.models import model_to_dict
from django.conf import settings
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from rest_framework import status
from rest_framework.permissions import IsAuthenticated


from marketing.models import *
from business.models import *
from .serializers import (
    GiftCreateSerializer,
    GiftUpdateSerializer,
    PointRequestCreateSerializer,
    serializers,
)

CLOUD_NAME = settings.CLOUDINARY_STORAGE["CLOUD_NAME"]


def get_image_url(image_path):
    return f"https://res.cloudinary.com/{CLOUD_NAME}/raw/upload/v1/{image_path}"


DRF_TO_HTML_INPUT_TYPE = {
    "CharField": "text",
    "EmailField": "email",
    "URLField": "url",
    "IntegerField": "number",
    "FloatField": "number",
    "DecimalField": "number",
    "BooleanField": "checkbox",
    "DateField": "date",
    "DateTimeField": "datetime-local",
    "TimeField": "time",
    "FileField": "file",
    "ImageField": "file",
    "PasswordField": "password",  # Custom mapping for password
    "ChoiceField": "select",  # This would require select/option in HTML
}


def get_serializer_schema(serializer_class):
    serializer = serializer_class()
    schema = {}

    for field_name, field in serializer.fields.items():
        field_type = field.__class__.__name__
        html_input_type = DRF_TO_HTML_INPUT_TYPE.get(
            field_type, "text"
        )  # Default to 'text' if no match

        schema[field_name] = {
            "label": field.label or field_name.capitalize(),
            "required": field.required,
            "read_only": field.read_only,
            "default": field.default if field.default != serializers.empty else None,
            "help_text": field.help_text,
            "html_input_type": html_input_type,
        }

    return schema


class BusinessMixin:
    permission_classes = [IsAuthenticated]

    # def dispatch(self, request, *args, **kwargs):
    #     d=super().dispatch(request, *args, **kwargs)

    #     self.business=request.auth.get("business_pk",None)
    #     if not self.business:
    #          raise PermissionDenied()
    #     return d

    def get_business(self, request):
        self.business = request.auth.get("business_pk", None)
        if not self.business:
            raise PermissionDenied()
        return self.business


class GiftAPIView(BusinessMixin, APIView):
    def options(self, request, *args, **kwargs):
        if self.metadata_class is None:
            return self.http_method_not_allowed(request, *args, **kwargs)
        data = self.metadata_class().determine_metadata(request, self)
        data["fields"] = get_serializer_schema(GiftCreateSerializer)
        return Response(data, status=status.HTTP_200_OK)

    def get(self, request):
        self.get_business(request)
        gifts = BusinessPointGifts.objects.filter(business=self.business)
        n_gifts = []
        for gift in gifts:
            n_gifts.append(
                {
                    **model_to_dict(
                        gift,
                        fields=[
                            "uuid",
                            "slug",
                            "title",
                            "description",
                            "points_count",
                            "active",
                        ],
                    ),
                    "pk": str(gift.pk),
                    "image": get_image_url(str(gift.image)),
                    "vouchers__count": gift.vouchers.count(),
                }
            )

        return Response(data={"gifts": n_gifts}, status=status.HTTP_200_OK)

    def post(self, request):
        self.get_business(request)
        print(self.business)
        serilaizer = GiftCreateSerializer(data=request.data)
        serilaizer.is_valid(raise_exception=True)
        # business=Business.objects.get(self.business)
        new_gift = serilaizer.save(business=Business.objects.get(pk=self.business))

        return Response(
            data={
                "title": new_gift.title,
                "description": new_gift.description,
                "active": new_gift.active,
                "pk": new_gift.pk,
                "slug": new_gift.slug,
                "image": get_image_url(str(new_gift.image)),
                "created": new_gift.created,
                "vouchers__count": new_gift.vouchers.count(),
            },
            status=status.HTTP_201_CREATED,
        )


class GiftUpdateAPIView(GiftAPIView):
    def post(self, request, pk):
        self.get_business(request)
        print(pk)
        gift = get_object_or_404(BusinessPointGifts, business=self.business, pk=pk)
        serilaizer = GiftUpdateSerializer(data=request.data, instance=gift)
        serilaizer.is_valid(raise_exception=True)
        updated_gift = serilaizer.save()
        return Response(
            data={
                "title": updated_gift.title,
                "description": updated_gift.description,
                "active": updated_gift.active,
                "pk": updated_gift.pk,
                "slug": updated_gift.slug,
                "image": get_image_url(str(updated_gift.image)),
                "created": updated_gift.created,
                "vouchers__count": updated_gift.vouchers.count(),
            },
            status=status.HTTP_202_ACCEPTED,
        )


class VoucherListAPiView(BusinessMixin, APIView):
    def get(self, request):
        self.get_business(request)
        vouchers = (
            Voucher.objects.filter(lead_point__business=self.business)
            .order_by("-earned_at")
            .select_related("gift")
        )
        vouchers_data = []
        for voucher in vouchers:
            vouchers_data.append(
                {
                    "uuid": voucher.uuid,
                    "valid_to": voucher.valid_to,
                    "used": voucher.used,
                    "used_at": voucher.used_at,
                    "earned_at": voucher.earned_at,
                    "gift": model_to_dict(
                        voucher.gift,
                        ["pk", "title", "description", "points_count", "image"],
                    ),
                    "lead": voucher.lead_point.lead.user.name,
                }
            )

        return Response(data={"vouchers": vouchers_data}, status=status.HTTP_200_OK)


class PointRequestCreate(BusinessMixin, APIView):
    def post(self, request):
        self.get_business(request)
        serializer = PointRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        point_request = serializer.save(business=Business.objects.get(pk=self.business))

        return Response(
            data={
                "uuid": point_request.uuid,
                "valid_from": point_request.valid_from,
                "valid_to": point_request.valid_to,
                "points": point_request.points,
                "comment": point_request.comment,
                "redeem_code":point_request.redeem_code,
                "pk": point_request.pk,
            },
            status=status.HTTP_201_CREATED,
        )
