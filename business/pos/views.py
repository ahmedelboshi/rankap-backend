# views.py

from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework import status
from rest_framework import serializers
from marketing.models import LeadPoints, BusinessPointGifts, TransactionLogs
from .serializers import BusinessPointGiftsSerializer, PosEmptySerializer
from django.db import transaction
from business.models import Pos
from .utils import create_jwt_token  # Assuming utils.py contains JWT utility functions

from django.conf import settings
import jwt


class JWTAuthenticationMixin(APIView):

    permission_required = None  # Define this in views that inherit this mixin

    def authenticate(self, request):
        token = request.headers.get("Authorization")
        if token is None:
            return None
        try:
            token = token.split(" ")[1]  # Strip "Bearer" from the token
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            return payload
        except IndexError:
            return None
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
        except Exception as e:
            return None

    def get_pos_user(self, request):
        payload = self.authenticate(request)
        if payload is None:
            return None
        try:
            return Pos.objects.get(pk=payload["pos_id"])
        except Pos.DoesNotExist:
            return None

    def has_permission(self, request, pos_user):
        """
        Checks if the POS user has the required permission to access the view.
        By default, it checks the permission set in `permission_required` attribute.
        """
        if not self.permission_required:
            return True  # No permission is required for this view

        # Check if the permission is a method on the POS user (implement custom permission checks if needed)
        return getattr(pos_user, f"has_{self.permission_required}_permission", False)

    def dispatch(self, request, *args, **kwargs):
        """
        Override dispatch to handle authentication and permission checks automatically.
        """
        self.args = args
        self.kwargs = kwargs
        request = self.initialize_request(request, *args, **kwargs)
        self.request = request
        self.headers = self.default_response_headers  # deprecate?

        pos_user = self.get_pos_user(request)
        if pos_user is None:
            # response.accepted_renderer = request.accepted_renderer
            response= Response(
                {"detail": "Authentication credentials were not provided or invalid."},
                status=status.HTTP_401_UNAUTHORIZED
            )
            
            return self.finalize_response(request, response, *args, **kwargs)


        # Handle permission check
        if not self.has_permission(request, pos_user):
            response= Response(
                {"detail": "You do not have permission to perform this action."},
                status=status.HTTP_403_FORBIDDEN,
            )
            return self.finalize_response(request, response, *args, **kwargs)
        self.pos_user = pos_user
        return super().dispatch(request, *args, **kwargs)


class POSLoginView(APIView):
    serializer_class = PosEmptySerializer

    def post(self, request):

        username = request.data.get("username")
        password = request.data.get("password")

        try:
            pos_user = Pos.objects.get(username=username)
        except Pos.DoesNotExist:
            return Response(
                {"error": "Invalid username or password"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not pos_user.check_password(password):
            return Response(
                {"error": "Invalid username or password"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Generate JWT token
        token = create_jwt_token(pos_user)
        return Response(
            {"token": token, "username": pos_user.username, "pos_id": pos_user.id},
            status=status.HTTP_200_OK,
        )


class GetClientView(JWTAuthenticationMixin):
    serializer_class = PosEmptySerializer

    def post(self, request):
        name = request.data.get("name", "").strip()
        phone_digits = request.data.get("phone_digits", "").strip()

        if not name or not phone_digits or len(phone_digits) != 5:
            return Response(
                {"error": "Name and last 5 digits of phone number are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        leads_points = LeadPoints.objects.filter(
            lead__phone_number__endswith=phone_digits, business=self.pos_user.business
        ).order_by("-updated_at")
        # name__icontains=name,

        # Prepare response data
        clients = []
        for lead_points in leads_points:
            # Get total points for the lead
            clients.append(
                {
                    "id": lead_points.pk,
                    "name": lead_points.lead.name.split(" ")[0],
                    "phone_digits": (
                        lead_points.lead.phone_number[-5:]
                        if lead_points.lead.phone_number
                        else ""
                    ),
                    "points": lead_points.points,
                }
            )

        return Response({"clients": clients}, status=status.HTTP_200_OK)


class GetGiftsView(JWTAuthenticationMixin):
    serializer_class = BusinessPointGiftsSerializer

    @extend_schema(operation_id="pos_gifts_list")
    def post(self, request):
        client_id = request.data.get("client_id")

        if not client_id:
            return Response(
                {"error": "Client ID is required."}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            lead_points = LeadPoints.objects.get(
                pk=client_id, business=self.pos_user.business
            )
        except LeadPoints.DoesNotExist:
            return Response(
                {"error": "Client not found."}, status=status.HTTP_404_NOT_FOUND
            )

        # Get available gifts based on the client's points
        available_gifts = BusinessPointGifts.objects.filter(
            business=self.pos_user.business,
            points_count__lte=lead_points.points,
            active=True,
        )

        serializer = BusinessPointGiftsSerializer(available_gifts, many=True)
        return Response({"gifts": serializer.data}, status=status.HTTP_200_OK)


class RedeemGiftView(JWTAuthenticationMixin):
    serializer_class = PosEmptySerializer

    @transaction.atomic
    @extend_schema(operation_id="pos_gifts_redeem")
    def post(self, request, client_id):
        gift_id = request.data.get("gift_id")

        if not gift_id:
            return Response(
                {"error": "Gift ID is required."}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            lead_points = LeadPoints.objects.get(
                pk=client_id, business=self.pos_user.business
            )
        except LeadPoints.DoesNotExist:
            return Response(
                {"error": "Client not found."}, status=status.HTTP_404_NOT_FOUND
            )

        try:
            gift = BusinessPointGifts.objects.select_for_update().get(
                id=gift_id, active=True, business=self.pos_user.business
            )
        except BusinessPointGifts.DoesNotExist:
            return Response(
                {"error": "Gift not found."}, status=status.HTTP_404_NOT_FOUND
            )

        # Get or create lead points for this business

        if lead_points.points < gift.points_count:
            return Response(
                {"error": "Insufficient points to redeem this gift."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Deduct points
        lead_points.points -= gift.points_count
        lead_points.save()

        # Log the transaction
        TransactionLogs.objects.create(
            lead=lead_points.lead,
            business=self.pos_user.business,
            description=f"Redeemed gift '{gift.title}' for {gift.points_count} points.",
        )

        return Response(
            {"message": "Gift redeemed successfully."}, status=status.HTTP_200_OK
        )
