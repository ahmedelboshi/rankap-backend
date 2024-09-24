from django.shortcuts import render
from django.contrib.auth import get_user_model
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework import serializers
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import ValidationError
from accounts.serializers import RegisterLeadSerializer
from django.utils.translation import gettext_lazy as _
# Create your views here.

User = get_user_model()

class CheckLead(APIView):
    def post(self,request):
        serializer = RegisterLeadSerializer(data=request.data)
        # check if there are user have same phone
        if serializer.is_valid():
            if User.objects.filter(phone=serializer.data['phone']).exists():
                raise ValidationError({"phone":_("User with this phone already exists")}) 
            # create user and make sure is not staff
            user = User.objects.create_user(phone=serializer.data['phone'],password=serializer.data['password'],name=serializer.data['name'],is_staff=False)

            return Response(status=status.HTTP_201_CREATED)
        return Response(serializer.errors,status=status.HTTP_400_BAD_REQUEST)
    
