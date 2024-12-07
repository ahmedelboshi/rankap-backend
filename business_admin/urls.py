from django.urls import path
from .auth_views import RegisterView, LoginView,RequestOTPView, VerifyOTPView,ChangePasswordView
from .views import GiftAPIView,GiftUpdateAPIView,VoucherListAPiView,PointRequestCreate

auth_urls = [
    path("register/", RegisterView.as_view(), name="business-register"),
    path("login/", LoginView.as_view(), name="business-login"),
    path('request-otp/', RequestOTPView.as_view(), name='request_otp'),
    path('verify-otp/', VerifyOTPView.as_view(), name='verify_otp'),
    path('change-password/', ChangePasswordView.as_view(), name='change_password'),

]

marketing_urls = [
    path("gifts/", GiftAPIView.as_view(), name="gifts"),
    path("gifts/<uuid:pk>/",GiftUpdateAPIView.as_view(), name="gifts_update"),
    path("vouchers/",VoucherListAPiView.as_view(), name="vouchers"),

    # point request
    path("point-request/", PointRequestCreate.as_view(), name="point-request"),
]

urlpatterns = []
urlpatterns += marketing_urls
urlpatterns += auth_urls