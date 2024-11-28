import time

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from marketing.models import LeadPoints,BusinessPointGifts,Voucher,PointsRequest
from .serializers import LeadPointSerializer,BusinessPointGiftsSerializer,BusinessLeadPointSerializer,VoucherSerializer
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

class LeadPointsListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        lead_points = LeadPoints.objects.select_related('business').filter(lead__user=request.user)  # Get lead points with their business info
        serializer = LeadPointSerializer(lead_points, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class LeadPointDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            lead_point = LeadPoints.objects.get(pk=pk,lead__user=request.user)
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
    def post(self, request, business_pk,gift_pk):
        lead_point = get_object_or_404(LeadPoints,business__pk=business_pk,lead__user=request.user)
  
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

