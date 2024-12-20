from django.urls import path
from .auth_views import RegisterView, LoginView,RequestOTPView, VerifyOTPView,ChangePasswordView
from .views import (GiftAPIView,GiftDetailUpdateAPIView,
                    PointRequestCreate,
                    VoucherListAPiView,VoucherMarkAsUsed,VoucherRedeem,
                    LeadPointsListView,LeadPointsVouchersListView)

auth_urls = [
    path("register/", RegisterView.as_view(), name="business-register"),
    path("login/", LoginView.as_view(), name="business-login"),
    path('request-otp/', RequestOTPView.as_view(), name='request_otp'),
    path('verify-otp/', VerifyOTPView.as_view(), name='verify_otp'),
    path('change-password/', ChangePasswordView.as_view(), name='change_password'),

]

marketing_urls = [
    path("gifts/", GiftAPIView.as_view(), name="gifts-list"),
    path("gifts/<uuid:pk>/",GiftDetailUpdateAPIView.as_view(), name="gifts_update"),
    path("vouchers/",VoucherListAPiView.as_view(), name="vouchers"),
    # path("vouchers/<uuid:pk>/",VoucherDeleteAPiView.as_view(), name="voucher-delete"),
    path("vouchers/mark-used/<uuid:pk>/",VoucherMarkAsUsed.as_view(), name="voucher-mark-used"),
    path("vouchers/redeem/",VoucherRedeem.as_view(), name="voucher-redeem"),
    # point request
    path("point-request/", PointRequestCreate.as_view(), name="point-request"),
    path("leads/", LeadPointsListView.as_view(), name="leads-list"),
    path("leads/<uuid:pk>/vouchers/", LeadPointsVouchersListView.as_view(), name="leadpoint-vouchers-list"),
]

urlpatterns = []
urlpatterns += marketing_urls
urlpatterns += auth_urls