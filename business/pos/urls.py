# urls.py

from django.urls import path
from .views import GetClientView, GetGiftsView, RedeemGiftView,POSLoginView

urlpatterns = [
    path('login/', POSLoginView.as_view(), name='pos_login'),
    path('get_client/', GetClientView.as_view(), name='get_client'),
    path('gifts/', GetGiftsView.as_view(), name='get_gifts'),
    path('gifts/<uuid:client_id>/', RedeemGiftView.as_view(), name='redeem_gift'),
]
