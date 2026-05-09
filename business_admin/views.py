from django.forms.models import model_to_dict
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from time import sleep

from marketing.models import *
from business.models import *
from .serializers import (
    GiftCreateSerializer,
    GiftUpdateSerializer,
    PointRequestCreateSerializer,
    BusinessAdminEmptySerializer,
)

def get_image_url(image_path):
    # return image_path
    return f"{settings.MEDIA_FULL_URL}/{image_path}"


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
    serializer_class = GiftCreateSerializer

    def options(self, request, *args, **kwargs):
        if self.metadata_class is None:
            return self.http_method_not_allowed(request, *args, **kwargs)
        data = self.metadata_class().determine_metadata(request, self)
        data["fields"] = get_serializer_schema(GiftCreateSerializer)
        return Response(data, status=status.HTTP_200_OK)

    @extend_schema(operation_id="business_gifts_list")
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

    @extend_schema(operation_id="business_gifts_create")
    def post(self, request):
        self.get_business(request)
        serializer = GiftCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # business=Business.objects.get(self.business)
        new_gift = serializer.save(business=Business.objects.get(pk=self.business))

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

class GiftDetailUpdateAPIView(GiftAPIView):
    serializer_class = GiftUpdateSerializer

    @extend_schema(operation_id="business_gifts_retrieve")
    def get(self, request, pk):
        self.get_business(request)
        gift = get_object_or_404(BusinessPointGifts, business=self.business, pk=pk)

        return Response(
            data={
                "title": gift.title,
                "description": gift.description,
                "active": gift.active,
                "pk": gift.pk,
                "slug": gift.slug,
                "image": get_image_url(str(gift.image)),
                "created": gift.created,
                "points_count":gift.points_count,
            },
            status=status.HTTP_202_ACCEPTED,
        )

    @extend_schema(operation_id="business_gifts_update")
    def post(self, request, pk):
        self.get_business(request)
        gift = get_object_or_404(BusinessPointGifts, business=self.business, pk=pk)
        serializer = GiftUpdateSerializer(data=request.data, instance=gift)
        serializer.is_valid(raise_exception=True)
        updated_gift = serializer.save()
        return Response(
            data={
                "title": updated_gift.title,
                "description": updated_gift.description,
                "active": updated_gift.active,
                "pk": updated_gift.pk,
                "slug": updated_gift.slug,
                "image": get_image_url(str(updated_gift.image)),
                "created": updated_gift.created,
                "points_count":updated_gift.points_count,
            },
            status=status.HTTP_202_ACCEPTED,
        )


    @extend_schema(operation_id="business_gifts_delete")
    def delete(self,request,pk):
        self.get_business(request)
        gift = get_object_or_404(BusinessPointGifts, business=self.business, pk=pk)

        gift.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class PointRequestCreate(BusinessMixin, APIView):
    serializer_class = PointRequestCreateSerializer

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

class VoucherListAPiView(BusinessMixin, APIView):
    serializer_class = BusinessAdminEmptySerializer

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
                    "valid_from":voucher.valid_from,
                    "used": voucher.used,
                    "used_at": voucher.used_at,
                    "earned_at": voucher.earned_at,
                    "gift":{**model_to_dict(
                        voucher.gift,
                        ["pk", "title", "description", "points_count"],
                         
                    ),"image":get_image_url(voucher.gift.image)},
                    "lead_point":voucher.lead_point.pk,
                    "lead":{
                        "name": voucher.lead_point.lead.user.name,
                        "pk":voucher.lead_point.lead.pk,
                        "phone":f"{voucher.lead_point.lead.user.phone[:2]}*****{voucher.lead_point.lead.user.phone[-4:]}"

                        },

                }
            )

        counts = {}
        gifts=[]
        page = True
        if page:
            unused_vouchers= vouchers.filter(used=False)
            exipred_vouchers = unused_vouchers.filter(valid_to__lt=timezone.now())

            used_vouchers = vouchers.filter(used=True)
            unused_vouchers_count = unused_vouchers.count()
            exipred_vouchers_count = exipred_vouchers.count()
            used_vouchers_count = used_vouchers.count()
            counts ={
                "vouchers_count":vouchers.count(),
                "unused_vouchers_count" :unused_vouchers_count,
                "expired_vouchers_count":exipred_vouchers_count,
                "used_vouchers_count":used_vouchers_count,
            }
            gifts = BusinessPointGifts.objects.filter(business=self.business,vouchers__isnull=False).distinct().values("pk","title")


        return Response(data={"vouchers": vouchers_data,"counts":counts, "gifts":gifts}, status=status.HTTP_200_OK)

class VoucherDeleteAPiView(BusinessMixin, APIView):
    serializer_class = BusinessAdminEmptySerializer

    def post(self, request, pk):
        # TODO add notification to history
        self.get_business(request)
        voucher = get_object_or_404(Voucher, business=self.business, pk=pk)
        voucher.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    

class VoucherMarkAsUsed(BusinessMixin, APIView):
    serializer_class = BusinessAdminEmptySerializer

    def post(self, request, pk):
        self.get_business(request)
        voucher = get_object_or_404(Voucher, lead_point__business=self.business, pk=pk)
        voucher.used = True
        voucher.used_at = timezone.now()
        voucher.save()
        return Response(status=status.HTTP_200_OK)
    
class VoucherRedeem(BusinessMixin, APIView):
    serializer_class = BusinessAdminEmptySerializer

    def post(self,request):
        redeem_code = request.data.get("redeem_code")
        if not redeem_code:
            return Response(status=status.HTTP_400_BAD_REQUEST)

        self.get_business(request)
        try:
            voucher = Voucher.objects.get(redeem_code=redeem_code)
        except Voucher.DoesNotExist:
            return Response({"error":_("Invalid Voucher")},status=status.HTTP_404_NOT_FOUND)
        
        if voucher.used:
            return Response({"error":_("Voucher already used")},status=status.HTTP_400_BAD_REQUEST)
        if voucher.valid_to and voucher.valid_to < timezone.now():
            return Response({"error":_("Voucher expired")},status=status.HTTP_400_BAD_REQUEST)
        if voucher.valid_from  and voucher.valid_from > timezone.now():
            return Response({"error":_("Voucher not valid yet")},status=status.HTTP_400_BAD_REQUEST)
        
        voucher.used=True
        voucher.used_at=timezone.now()
        voucher.save()
        voucher_data = {
                    "uuid": voucher.uuid,
                    "valid_to": voucher.valid_to,
                    "valid_from":voucher.valid_from,
                    "used": voucher.used,
                    "used_at": voucher.used_at,
                    "earned_at": voucher.earned_at,
                    "gift":{**model_to_dict(
                        voucher.gift,
                        ["pk", "title", "description", "points_count"],
                         
                    ),"image":get_image_url(voucher.gift.image)},
                    "lead_point":voucher.lead_point.pk,
                    "lead":{
                        "name": voucher.lead_point.lead.user.name,
                        "pk":voucher.lead_point.lead.pk,
                        "phone":f"{voucher.lead_point.lead.user.phone[:2]}*****{voucher.lead_point.lead.user.phone[-4:]}"

                        },

                }

        return Response(data={"voucher":voucher_data},status=status.HTTP_200_OK)
    


class LeadPointsListView(BusinessMixin,APIView):
    serializer_class = BusinessAdminEmptySerializer

    def get(self,request):
        self.get_business(request)
        leads=LeadPoints.objects.filter(business=self.business).values("pk","lead__user__name","lead__user__phone","points","add_at")
        # import time
        # time.sleep(1)
        leads_data = []
        for lead in leads:
            data = {
                "pk":lead["pk"],
                "user":{
                    "name":lead["lead__user__name"],
                    "phone":lead["lead__user__phone"],
                },
                "points":lead["points"],
                "add_at":lead["add_at"],

            }
            leads_data.append(data)
        # TODO add pagination 

        # leads_data = 1 *list(leads_data)
        return Response(data={"leads":leads_data},status=status.HTTP_200_OK)
    

class LeadPointsVouchersListView(BusinessMixin,APIView):
    serializer_class = BusinessAdminEmptySerializer

    def get(self,request,pk):
        self.get_business(request)
        try:
            lead_point = LeadPoints.objects.prefetch_related("vouchers").get(pk=pk,business=self.business)
        except LeadPoints.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

        vouchers_data = lead_point.vouchers.all().order_by( "-earned_at").values("used","used_at","valid_to","valid_from","earned_at","gift__title","gift__pk","pk")
        for voucher in vouchers_data:
            voucher['gift']={
                "title":voucher['gift__title'],
                "pk":voucher['gift__pk']
            }
            del voucher['gift__title']
            del voucher['gift__pk']
        return Response(data={"vouchers":vouchers_data},status=status.HTTP_200_OK)
        # lead_point_data = model_to_dict(lead_point,["pk","points","add_at"])

