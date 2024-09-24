from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from marketing.models import LeadPoints,BusinessPointGifts
from .serializers import LeadPointSerializer,BusinessPointGiftsSerializer,BusinessLeadPointSerializer,VoucherSerializer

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
            vouchers = lead_point.vouchers.filter(used=False)
            voucher_serializer = VoucherSerializer(vouchers, many=True)
            gifts = BusinessPointGifts.objects.filter(business=lead_point.business,active=True)  # Get gifts for the lead point's business
            business_serializer = BusinessLeadPointSerializer(lead_point.business)
            serializer = BusinessPointGiftsSerializer(gifts, many=True)
            return Response({"business": business_serializer.data,"gifts": serializer.data,"points":lead_point.points, "vouchers": voucher_serializer.data}, status=status.HTTP_200_OK)
        except LeadPoints.DoesNotExist:
            return Response({"error": "Lead point not found"}, status=status.HTTP_404_NOT_FOUND)