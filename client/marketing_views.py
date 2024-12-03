import time

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from marketing.models import LeadPoints,BusinessPointGifts,Voucher,PointsRequest
from business.models import Business
from .serializers import LeadPointSerializer,BusinessPointGiftsSerializer,BusinessLeadPointSerializer,VoucherSerializer
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.conf import settings
from django.forms.models import model_to_dict

CLOUD_NAME = settings.CLOUDINARY_STORAGE['CLOUD_NAME']

def get_image_url(image_path):
        return f"https://res.cloudinary.com/{CLOUD_NAME}/raw/upload/v1/{image_path}"

class LeadPointsListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        lead_points = LeadPoints.objects.select_related('business').filter(lead__user=request.user)  # Get lead points with their business info
        serializer = LeadPointSerializer(lead_points, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class BusinessDetailView(APIView):
    def get(self,request,slug):
        try:
            business = Business.objects.prefetch_related("gifts").get(slug=slug,active=True)
        except Business.DoesNotExist:
            return Response(status=404)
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
        print("-"*50)
        print(voucher_data)    
        print("-"*50)

        business_data = model_to_dict(business,fields=["pk","title","description","slug"])
        business_data["logo_url"]=get_image_url(business.logo)
        lead_point_data = model_to_dict(lead_point,fields=["pk","points"])
        return Response({"business":business_data,"lead_point":lead_point_data,"gifts":gifts_data,"vouchers":vouchers_data},status=status.HTTP_200_OK)


class LeadPointDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_pk):
        try:
            lead_point = LeadPoints.objects.get(business__pk=business_pk,lead__user=request.user)
            vouchers = lead_point.vouchers.filter(used=False).order_by("-earned_at")
            voucher_serializer = VoucherSerializer(vouchers, many=True)
            gifts = BusinessPointGifts.objects.filter(business=lead_point.business,active=True)  # Get gifts for the lead point's business
            business_serializer = BusinessLeadPointSerializer(lead_point.business)
            serializer = BusinessPointGiftsSerializer(gifts, many=True)
            return Response({"business": business_serializer.data,"gifts": serializer.data,"points":lead_point.points, "vouchers": voucher_serializer.data}, status=status.HTTP_200_OK)
        except LeadPoints.DoesNotExist:
            return Response({"error": "Lead point not found"}, status=status.HTTP_404_NOT_FOUND)
        
class ClaimGiftView(APIView):
    permission_classes = [IsAuthenticated]
    
    @transaction.atomic
    def post(self, request, business_slug,gift_pk):
        lead_point = get_object_or_404(LeadPoints,business__slug=business_slug,lead__user=request.user)
  
        gift = get_object_or_404(BusinessPointGifts,pk=gift_pk,active=True)

        if lead_point.points >= gift.points_count:
            lead_point.points -= gift.points_count
            lead_point.save()

            voucher=Voucher(gift=gift,lead_point=lead_point)
            voucher.save()
            voucher_serialzer = VoucherSerializer(instance=voucher)
            lead_point_serialzer = LeadPointSerializer(instance=lead_point)
            return Response({"voucher":voucher_serialzer.data,"lead_point":lead_point_serialzer.data},status=status.HTTP_201_CREATED)
        return Response({"error":_("Not enough points to claim this gift")},status=status.HTTP_400_BAD_REQUEST)
    
class RedeemPointsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self,request):
        redeem_code = request.data.get('redeem_code',None)
        if not redeem_code:
            return Response({"error":_("Redeem code is required")},status=status.HTTP_400_BAD_REQUEST)
        try:
            points_request = PointsRequest.objects.get(redeem_code=redeem_code )
        except PointsRequest.DoesNotExist:
            return Response({"error":_("Invalid redeem code")},status=status.HTTP_400_BAD_REQUEST)
        # check if used 
        if points_request.used:
            return Response({"error":_("This point request is already used")},status=status.HTTP_400_BAD_REQUEST)

        if points_request.valid_to and points_request.valid_to < timezone.now():
            return Response({"error":_("This point request is not valid")},status=status.HTTP_400_BAD_REQUEST)

        if points_request.valid_from and points_request.valid_from > timezone.now():
            return Response({"error":_("This point request is not valid yet")},status=status.HTTP_400_BAD_REQUEST)


        # create or get lead point
        lead_point,created = LeadPoints.objects.get_or_create(lead__user=request.user,business=points_request.business,defaults={"points":points_request.points})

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