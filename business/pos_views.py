from django.contrib.auth.hashers import check_password
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import POS
from .pos.utils import create_jwt_token  # Assuming utils.py contains JWT utility functions

class POSLoginView(APIView):
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')

        try:
            pos_user = POS.objects.get(username=username)
        except POS.DoesNotExist:
            return Response({"error": "Invalid username or password"}, status=status.HTTP_401_UNAUTHORIZED)

        if not check_password(password, pos_user.password):
            return Response({"error": "Invalid username or password"}, status=status.HTTP_401_UNAUTHORIZED)

        # Generate JWT token
        token = create_jwt_token(pos_user)
        return Response({
            'token': token,
            'username': pos_user.username,
            'pos_id': pos_user.id
        }, status=status.HTTP_200_OK)
