from rest_framework_simplejwt.views import (
    TokenRefreshView,
)
from django.urls import path
from .auth_views import RegisterView, LoginView
from .marketing_views import LeadPointsListView,LeadPointDetailView,ClaimGiftView,RedeemPointsAPIView,VoucherListAPIView,BusinessDetailView,OrderCreateView,ShippingAddressViewSet


marketing_urls=[
    path('lead-points/', LeadPointsListView.as_view(), name='lead-points-list'),
    path('lead-points/<uuid:pk>/', LeadPointDetailView.as_view(), name='lead-point-detail'),
    path('voucher/',VoucherListAPIView.as_view(),name="voucher-list"),
    path("voucher/claim/<slug:business_slug>/<uuid:gift_pk>/",ClaimGiftView.as_view(),name="claim-gift"),
    path("redeem/",RedeemPointsAPIView.as_view(),name="redeem-code"),
    path("business/<slug:slug>/",BusinessDetailView.as_view(),name="business-detail"),
    path("orders/create/", OrderCreateView.as_view(), name="order-create"),
]

urlpatterns = [
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path("login/",LoginView.as_view(),name="login"),
    path("register/",RegisterView.as_view(),name="register"),
]

urlpatterns+=marketing_urls
from rest_framework.routers import DefaultRouter
router = DefaultRouter()
router.register(r'shipping-addresses', ShippingAddressViewSet, basename='shipping-address')
urlpatterns += router.urls