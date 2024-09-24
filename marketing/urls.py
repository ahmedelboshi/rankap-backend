from django.urls import path
from marketing.views import RedeemPointsView,RedeemPointsAPIView,CheckLeadExists


urlpatterns = [
    path("api/marketing/check_lead/", CheckLeadExists.as_view(), name="api-check-lead"),
    path("api/marketing/redeem/<uuid:uuid>/", RedeemPointsAPIView.as_view(), name="api-redeem-points"),
    path("marketing/redeem/<uuid:uuid>/", RedeemPointsView.as_view(), name="redeem-points"),
]
