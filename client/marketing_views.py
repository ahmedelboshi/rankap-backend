import time

from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiParameter, OpenApiTypes, OpenApiExample

from marketing.models import LeadPoints,BusinessPointGifts,Voucher,PointsRequest
from business.models import Business,Branch
from shop.models import Product, BranchProduct, Category, Order, create_order, ClientShippingAddress
from decimal import Decimal, InvalidOperation
from django.utils import translation
from django.utils.translation import get_language_from_request
from .serializers import LeadPointSerializer,BusinessPointGiftsSerializer,BusinessLeadPointSerializer,VoucherSerializer,ClientShippingAddressSerializer,OrderSerializer,OrderCreateSerializer
from .api_utils import error_response, validation_error_response
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.conf import settings
from django.forms.models import model_to_dict

def get_image_url(image_path):
    # return image_path
    return f"{settings.MEDIA_FULL_URL}/{image_path}"

class LeadPointsListView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LeadPointSerializer

    @extend_schema(operation_id="client_lead_points_list")
    def get(self, request):
        lead_points = LeadPoints.objects.select_related('business').filter(lead__user=request.user)  # Get lead points with their business info
        serializer = LeadPointSerializer(lead_points, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class BusinessDetailView(APIView):
    serializer_class = BusinessLeadPointSerializer

    def get(self,request,slug):
        try:
            business = Business.objects.prefetch_related("gifts").get(slug=slug,active=True)
        except Business.DoesNotExist:
            return error_response({"slug": [_("Business not found")]}, message=_("Business not found"), status_code=status.HTTP_404_NOT_FOUND)
        lead_point = LeadPoints.objects.prefetch_related("vouchers").filter(business=business,lead__user=request.user).first()
        gifts_data=[{**b,"image_url":get_image_url(b["image"])} for b in business.gifts.filter(active=True).values("pk","title","description","points_count","image")]
        vouchers=lead_point.vouchers.filter(used=False).order_by("-earned_at").values("gift__pk","redeem_code","valid_from","valid_to")
        vouchers_data = []

        for voucher in vouchers:
            voucher_data={**voucher}
            # add gift for each voucher
            gift_founded = False
            for gift in gifts_data:
                if voucher["gift__pk"] == gift["pk"]:
                    voucher_data["gift"]=gift
                    gift_founded = True
                    break

            if not gift_founded:
                gift = BusinessPointGifts.objects.get(pk=voucher["gift__pk"]).values("pk","title","description","points_count","image")
    
                voucher_data["gift"]={**gift,"image_url":get_image_url(gift["image"])}

            vouchers_data.append(voucher_data)
 
        business_data = model_to_dict(business,fields=["pk","title","description","slug"])
        business_data["logo_url"]=get_image_url(business.logo)
        lead_point_data = model_to_dict(lead_point,fields=["pk","points"])
        branches = Branch.objects.filter(business=business,active=True).values("pk","name","address")
        
        return Response({"business":business_data,"lead_point":lead_point_data,"gifts":gifts_data,"vouchers":vouchers_data,"branches":branches},status=status.HTTP_200_OK)



class BranchProductsView(APIView):
    def get(self, request, business_slug, branch_slug):
        branch = get_object_or_404(Branch, business__slug=business_slug, slug=branch_slug, active=True)
        # Category model may not have an `active` field in some deployments,
        # so only filter by business here and handle active at the product level.
        categories_qs = list(Category.objects.filter(business=branch.business).values("pk", "name", "slug"))
        categories_map = {c["pk"]: {"category": c, "product": []} for c in categories_qs}

        branch_products = BranchProduct.objects.filter(branch=branch, active=True).select_related("product__category")

        for bp in branch_products:
            product = bp.product
            # Some Product models may not have an `active` flag; default to active.
            if not getattr(product, "active", True):
                continue
            product_data = model_to_dict(product, fields=["pk", "name", "slug", "description", "price"])
            product_data["price"] = bp.price

            if product.category and product.category.pk in categories_map:
                categories_map[product.category.pk]["product"].append(product_data)
            else:
                # group uncategorized or products whose category isn't active
                if None not in categories_map:
                    categories_map[None] = {"category": {"pk": None, "name": "Uncategorized", "slug": "uncategorized"}, "product": []}
                categories_map[None]["product"].append(product_data)

        result = list(categories_map.values())
        return Response(result, status=status.HTTP_200_OK)
    

class LeadPointDetailView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LeadPointSerializer

    @extend_schema(operation_id="client_lead_points_retrieve")
    def get(self, request, pk):
        try:
            # URL provides the LeadPoints PK
            lead_point = LeadPoints.objects.get(pk=pk, lead__user=request.user)
            vouchers = lead_point.vouchers.filter(used=False).order_by("-earned_at")
            voucher_serializer = VoucherSerializer(vouchers, many=True)
            gifts = BusinessPointGifts.objects.filter(business=lead_point.business,active=True)  # Get gifts for the lead point's business
            business_serializer = BusinessLeadPointSerializer(lead_point.business)
            serializer = BusinessPointGiftsSerializer(gifts, many=True)
            return Response({"business": business_serializer.data,"gifts": serializer.data,"points":lead_point.points, "vouchers": voucher_serializer.data}, status=status.HTTP_200_OK)
        except LeadPoints.DoesNotExist:
            return error_response({"non_field_errors": [_("Lead point not found")]}, message=_("Lead point not found"), status_code=status.HTTP_404_NOT_FOUND)
        
class ClaimGiftView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = VoucherSerializer

    @transaction.atomic
    def post(self, request, business_slug,gift_pk):
        lead_point = get_object_or_404(LeadPoints,business__slug=business_slug,lead__user=request.user)
  
        gift = get_object_or_404(BusinessPointGifts,pk=gift_pk,active=True)

        if lead_point.points >= gift.points_count:
            lead_point.points -= gift.points_count
            lead_point.save()

            voucher = Voucher(gift=gift, lead_point=lead_point)
            voucher.save()
            voucher_serialzer = VoucherSerializer(instance=voucher)
            lead_point_serialzer = LeadPointSerializer(instance=lead_point)
            return Response({"voucher": voucher_serialzer.data, "lead_point": lead_point_serialzer.data}, status=status.HTTP_201_CREATED)
        return error_response({"non_field_errors": [_("Not enough points to claim this gift")]}, message=_("Not enough points to claim this gift"), status_code=status.HTTP_400_BAD_REQUEST)
    
class RedeemPointsAPIView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LeadPointSerializer

    def post(self,request):
        redeem_code = request.data.get('redeem_code',None)
        if not redeem_code:
            return validation_error_response({"redeem_code": [_("Redeem code is required")]}, message=_("Redeem code is required"), status_code=status.HTTP_400_BAD_REQUEST)
        try:
            points_request = PointsRequest.objects.get(redeem_code=redeem_code )
        except PointsRequest.DoesNotExist:
            return validation_error_response({"redeem_code": [_("Invalid redeem code")]}, message=_("Invalid redeem code"), status_code=status.HTTP_400_BAD_REQUEST)
        # check if used 
        if points_request.used:
            return validation_error_response({"redeem_code": [_("This point request is already used")]}, message=_("This point request is already used"), status_code=status.HTTP_400_BAD_REQUEST)

        if points_request.valid_to and points_request.valid_to < timezone.now():
            return validation_error_response({"redeem_code": [_("This point request is not valid")]}, message=_("This point request is not valid"), status_code=status.HTTP_400_BAD_REQUEST)

        if points_request.valid_from and points_request.valid_from > timezone.now():
            return validation_error_response({"redeem_code": [_("This point request is not valid yet")]}, message=_("This point request is not valid yet"), status_code=status.HTTP_400_BAD_REQUEST)


        # create or get lead point
        lead_point,created = LeadPoints.objects.get_or_create(lead=request.user.lead,business=points_request.business,defaults={"points":points_request.points})

        # set point request used
        points_request.used=True
        points_request.save()
        # if not created update lead point
        if not created:
            lead_point.points += points_request.points
            lead_point.save()
        return Response(status=status.HTTP_200_OK,data={"lead_point":LeadPointSerializer(lead_point).data})
        # return Response(serializer.errors,status=status.HTTP_400_BAD_REQUEST)


class VoucherListAPIView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = VoucherSerializer

    def get(self,request):
        vouchers=Voucher.objects.filter(lead_point__lead__user=request.user,used=False)
        data = vouchers.values("pk","valid_from","valid_to","redeem_code","gift__title","gift__description","gift__image","gift__business__title","gift__business__pk","gift__business__slug","gift__business__logo")
        new_data = []
        for v in data:
            new_data.append({
                "pk":v["pk"],
                "valid_from":v["valid_from"],
                "valid_to":v["valid_to"],
                "redeem_code":v["redeem_code"],
                "gift":{
                "title":v["gift__title"],
                "description":v["gift__description"],
                "image_url":get_image_url(v["gift__image"]),

                "business":{
                    "title":v["gift__business__title"],
                    "slug":v["gift__business__slug"],
                    "pk":v["gift__business__pk"],
                    "logo":get_image_url(v["gift__business__logo"])
                }
            }})
        return Response(new_data,status=status.HTTP_200_OK)
    

class OrderCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Create Order",
        description="Create a new order for a specific branch with multiple items, quantities, and optional user notes.",
        request=OrderCreateSerializer,
        responses={
            201: OpenApiResponse(description="Order created successfully"),
            400: OpenApiResponse(description="Validation error or business logic failure"),
            401: OpenApiResponse(description="Authentication required")
        },
        tags=["Orders"],
        examples=[
            OpenApiExample(
                'OrderCreateRequest',
                summary='Example order creation request',
                value={
                    "branch_pk": "11111111-1111-1111-1111-111111111111",
                    "items": [
                        {"branch_product_id": "22222222-2222-2222-2222-222222222222", "quantity": 2}
                    ],
                    "order_type": "delivery",
                    "shipping_address": {"address": "123 Main St, Cairo"},
                    "notes": "Leave at door",
                    "total_price": "39.90"
                },
                request_only=True,
            ),
            OpenApiExample(
                'OrderCreateResponse',
                summary='Successful order response',
                value={
                    "id": "33333333-3333-3333-3333-333333333333",
                    "order_type": "delivery",
                    "branch": "11111111-1111-1111-1111-111111111111",
                    "client": "44444444-4444-4444-4444-444444444444",
                    "order_details": [{"branch_product_id": "22222222-2222-2222-2222-222222222222", "quantity": 2, "price": "19.95"}],
                    "cost_details": {"subtotal": "39.90"},
                    "total_price": "39.90",
                    "created_at": "2026-05-09T21:30:00Z",
                    "address": {"id": "55555555-5555-5555-5555-555555555555", "address": "123 Main St, Cairo"},
                    "status": "pending",
                    "notes": "Leave at door"
                },
                response_only=True,
                status_codes=["201"],
            ),
        ],
    )
    def post(self, request):
        # Activate language from request for localized error messages
        lang = get_language_from_request(request)
        with translation.override(lang):
            serializer = OrderCreateSerializer(data=request.data)
            if not serializer.is_valid():
                return Response({"errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

            validated = serializer.validated_data

            branch_pk = validated.get("branch_pk")
            try:
                branch = Branch.objects.get(pk=branch_pk, active=True)
            except Branch.DoesNotExist:
                return Response({"errors": {"branch_pk": [_("Branch not found")] }}, status=status.HTTP_400_BAD_REQUEST)

            items = validated.get("items", [])
            branch_product_ids = [it.get("branch_product_id") for it in items]

            bps_qs = BranchProduct.objects.filter(pk__in=branch_product_ids, branch=branch, active=True).select_related("product")
            found_ids = {str(bp.pk) for bp in bps_qs}
            requested_ids = {str(x) for x in branch_product_ids}
            missing = requested_ids - found_ids
            if missing:
                return Response({"errors": {"items": [_("Some branch products not found or inactive: %s") % ", ".join(sorted(missing))]}}, status=status.HTTP_400_BAD_REQUEST)

            bp_map = {str(bp.pk): bp for bp in bps_qs}

            bp_list = []
            subtotal = Decimal("0")
            for it in items:
                bpid = str(it.get("branch_product_id"))
                qty = int(it.get("quantity", 1))
                bp = bp_map.get(bpid)
                bp_list.append((bp, qty))
                subtotal += (Decimal(bp.price) * qty)

            provided_total = validated.get("total_price", None)
            if provided_total is not None:
                try:
                    provided_total_dec = Decimal(str(provided_total))
                except InvalidOperation:
                    return Response({"errors": {"total_price": [_("Invalid total_price")] }}, status=status.HTTP_400_BAD_REQUEST)
                if provided_total_dec != subtotal:
                    return Response({"errors": {"total_price": [_("Total price does not match computed subtotal"), {"expected": str(subtotal), "provided": str(provided_total_dec)}]}}, status=status.HTTP_400_BAD_REQUEST)
                total_price = provided_total_dec
            else:
                total_price = subtotal

            order_type = validated.get("order_type", "pickup")
            shipping_address = None
            if order_type == "delivery":
                address_data = validated.get("shipping_address")
                if not address_data:
                    return Response({"errors": {"shipping_address": [_("shipping_address is required for delivery")] }}, status=status.HTTP_400_BAD_REQUEST)
                shipping_address = ClientShippingAddress.objects.create(client=request.user, address=address_data)

            cost_details = {"subtotal": str(subtotal)}

            notes = validated.get("notes")
            order = create_order(
                branch,
                request.user,
                bp_list,
                cost_details,
                total_price,
                shipping_address=shipping_address,
                order_type=order_type,
                notes=notes,
            )

            order_serializer = OrderSerializer(order)
            return Response(order_serializer.data, status=status.HTTP_201_CREATED)
    
@extend_schema(
    tags=["Shipping"],
    parameters=[
        OpenApiParameter(name="pk", type=OpenApiTypes.UUID, location=OpenApiParameter.PATH),
        OpenApiParameter(name="id", type=OpenApiTypes.UUID, location=OpenApiParameter.PATH),
    ],
)
class ShippingAddressViewSet(viewsets.ModelViewSet):
    """Allow authenticated users to manage their shipping addresses only."""
    serializer_class = ClientShippingAddressSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "pk"

    def get_queryset(self):
        return ClientShippingAddress.objects.filter(client=self.request.user).order_by("-last_use_at", "-created_at")

    def perform_create(self, serializer):
        serializer.save(client=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        # update last_use_at on retrieval
        instance = self.get_object()
        instance.last_use_at = timezone.now()
        instance.save(update_fields=["last_use_at"])
        return super().retrieve(request, *args, **kwargs)