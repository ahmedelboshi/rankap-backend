from django.shortcuts import render, get_object_or_404
from django.views import View
from marketing.models import PointsRequest,LeadPoints,Lead
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class RedeemPintsSerializer(serializers.Serializer):
    phone = serializers.CharField()
    name = serializers.CharField(required=False)

    # Todo validate phone number
    def validate(self, attrs):
        return super().validate(attrs)

class LeadSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=50)
    phone = serializers.CharField(max_length=20)

class CreateLeadAPIView(APIView):
    def post(self,request):
        serializer = LeadSerializer(data=request.data)
        if serializer.is_valid():
            try:
                lead = Lead.objects.get(phone=serializer.data['phone'])
                raise ValidationError(_("Lead with this phone already exists"))
            except Lead.DoesNotExist:
                lead = Lead.objects.create(phone=serializer.data['phone'],name=serializer.data['name'])
            return Response(status=status.HTTP_201_CREATED)
class CheckLeadExists(APIView):
    def post(self,request):
        phone = request.data.get('phone')
        # Todo validate phone
        if not phone:
            raise ValidationError(_("phone is required"))
        try:
            lead = Lead.objects.get(phone_number=phone)
            return Response({"name":lead.name.split(" ")[0]},status=status.HTTP_200_OK)
        except Lead.DoesNotExist:
            return Response(status=status.HTTP_202_ACCEPTED)

class RedeemPointsAPIView(APIView):
    def post(self,request,uuid):
        serializer = RedeemPintsSerializer(data=request.data)
        if serializer.is_valid():

            points_request = get_object_or_404(PointsRequest,uuid=uuid)
            # check if used 
            if points_request.used:
                raise ValidationError(_("This point request is already used"))
            # validate time
            if points_request.start_date and points_request.start_date > timezone.now():
                raise ValidationError(_("This point request is not valid"))
            
            if points_request.end_date and points_request.end_date < timezone.now():
                raise ValidationError(_("This point request is not valid"))


            # check if lead already
            # create or get lead
            try:
                lead = Lead.objects.get(phone_number=serializer.data['phone'])
            except Lead.DoesNotExist:
                lead,created = Lead.objects.get_or_create(phone_number=serializer.data['phone'],name=serializer.data['name'])
            # create or get lead point
            lead_point,created = LeadPoints.objects.get_or_create(lead=lead,business=points_request.campaign.business,defaults={"points":points_request.amount})

            # set point request used
            points_request.used=True
            points_request.save()
            # if not created update lead point
            if not created:
                lead_point.points += points_request.amount
                lead_point.save()

            return Response(status=status.HTTP_200_OK)
        return Response(serializer.errors,status=status.HTTP_400_BAD_REQUEST)


# Create your views here.
class RedeemPointsView(View):
    def get(self,request,uuid):
        # validate time
        # Todo validate camping and add redis to speed up the process
        try:
            points_request = PointsRequest.objects.get(uuid=uuid)
            if points_request.used:
                error = _("This point request is already used")
                raise ValidationError(error)
            # validate time
            if points_request.start_date and points_request.start_date > timezone.now():
                error = _("This point request is not active yet")
                raise ValidationError(error)
            
            if points_request.end_date and points_request.end_date < timezone.now():
                error = _("This point request is expired")
                raise ValidationError(error)
        except:
            return render(request,template_name="client/invalid_redeem_review_points.html",context={"error":error})
        return render(request,template_name="client/readme_review_points.html",context={"points_request":points_request,"redeem_uuid":uuid})

    def post(self,request,uuid):
        pass


# class Apply