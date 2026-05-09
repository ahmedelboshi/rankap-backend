# API Inventory

| App | Path | View | Methods | Annotated (Yes/No) |
|-----|------|------|---------|-------------------|
| **POS** (business.pos) | `/api/pos/login/` | `POSLoginView` | POST | No |
| **POS** (business.pos) | `/api/pos/get_client/` | `GetClientView` | POST | No |
| **POS** (business.pos) | `/api/pos/gifts/` | `GetGiftsView` | POST | No |
| **POS** (business.pos) | `/api/pos/gifts/<uuid:client_id>/` | `RedeemGiftView` | POST | No |
| **Client** | `/api/client/token/refresh/` | `TokenRefreshView` | POST | No |
| **Client** | `/api/client/login/` | `LoginView` | POST | No |
| **Client** | `/api/client/register/` | `RegisterView` | POST | No |
| **Client** | `/api/client/lead-points/` | `LeadPointsListView` | GET | No |
| **Client** | `/api/client/lead-points/<uuid:pk>/` | `LeadPointDetailView` | GET | No |
| **Client** | `/api/client/voucher/` | `VoucherListAPIView` | GET | No |
| **Client** | `/api/client/voucher/claim/<slug:business_slug>/<uuid:gift_pk>/` | `ClaimGiftView` | POST | No |
| **Client** | `/api/client/redeem/` | `RedeemPointsAPIView` | POST | No |
| **Client** | `/api/client/business/<slug:slug>/` | `BusinessDetailView` | GET | No |
| **Client** | `/api/client/orders/create/` | `OrderCreateView` | POST | No |
| **Client** | `/api/client/shipping-addresses/` | `ShippingAddressViewSet` | LIST, CREATE | No |
| **Client** | `/api/client/shipping-addresses/{id}/` | `ShippingAddressViewSet` | GET, PUT, PATCH, DELETE | No |
| **Business Admin** | `/api/business/register/` | `RegisterView` | POST | No |
| **Business Admin** | `/api/business/login/` | `LoginView` | POST | Yes |
| **Business Admin** | `/api/business/request-otp/` | `RequestOTPView` | POST | No |
| **Business Admin** | `/api/business/verify-otp/` | `VerifyOTPView` | POST | No |
| **Business Admin** | `/api/business/change-password/` | `ChangePasswordView` | POST | Yes |
| **Business Admin** | `/api/business/gifts/` | `GiftAPIView` | GET, POST | No |
| **Business Admin** | `/api/business/gifts/<uuid:pk>/` | `GiftDetailUpdateAPIView` | GET, POST, DELETE | No |
| **Business Admin** | `/api/business/vouchers/` | `VoucherListAPiView` | GET | No |
| **Business Admin** | `/api/business/vouchers/mark-used/<uuid:pk>/` | `VoucherMarkAsUsed` | POST | No |
| **Business Admin** | `/api/business/vouchers/redeem/` | `VoucherRedeem` | POST | No |
| **Business Admin** | `/api/business/point-request/` | `PointRequestCreate` | POST | No |
| **Business Admin** | `/api/business/leads/` | `LeadPointsListView` | GET | No |
| **Business Admin** | `/api/business/leads/<uuid:pk>/vouchers/` | `LeadPointsVouchersListView` | GET | No |
| **Internal** | `/api/schema/` | `SpectacularAPIView` | GET | No |
| **Internal** | `/api/schema/swagger-ui/` | `SpectacularSwaggerView` | GET | No |
| **Internal** | `/api/schema/redoc/` | `SpectacularRedocView` | GET | No |
