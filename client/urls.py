from rest_framework_simplejwt.views import (
    TokenRefreshView,
)
from django.urls import path
from .auth_views import RegisterView, LoginView
from .marketing_views import LeadPointsListView,LeadPointDetailView,ClaimGiftView,RedeemPointsAPIView


marketing_urls=[
    path('lead-points/', LeadPointsListView.as_view(), name='lead-points-list'),
    path('lead-points/<uuid:pk>/', LeadPointDetailView.as_view(), name='lead-point-detail'),
    path("voucher/claim/<uuid:business_pk>/<uuid:gift_pk>/",ClaimGiftView.as_view(),name="claim-gift"),
    path("redeem/",RedeemPointsAPIView.as_view(),name="redeem-code")
]

urlpatterns = [
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path("login/",LoginView.as_view(),name="login"),
    path("register/",RegisterView.as_view(),name="register"),
]

urlpatterns+=marketing_urls