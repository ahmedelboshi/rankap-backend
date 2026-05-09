# Client API (prefix: /api/client/)

This document describes the client-facing REST API provided by the Django backend (mounted at `/api/client/`). It covers authentication, lead points, vouchers, business details, order creation, and shipping-address management. All responses use the standardized error shape when an error occurs (see "Error responses").

**Authentication**
- POST /api/client/register/  — Registers a new user.
  - Body: `{ "phone": "0123456789", "password": "pass", "confirm_password": "pass", "name": "Alice" }`
  - Success: 201 Created
    - `{ "token": "<access>", "refresh_token": "<refresh>", "user": { "name": "Alice", "phone": "012..." } }`

- POST /api/client/login/  — Login with phone and password.
  - Body: `{ "phone": "0123456789", "password": "pass" }`
  - Success: 200 OK (same shape as register: `token`, `refresh_token`, `user`).

- POST /api/client/token/refresh/  — Refresh access token (SimpleJWT).
  - Body: `{ "refresh": "<refresh_token>" }`
  - Success: 200 OK: `{ "access": "<new_access_token>" }`

Notes: protected endpoints require the `Authorization: Bearer <access_token>` header.

**Lead Points & Vouchers**
- GET /api/client/lead-points/ — List lead points for the current user.
  - Auth required. Returns an array of objects: `pk`, `business` (nested: `pk`, `title`, `slug`, `logo_url`), `points`.

- GET /api/client/lead-points/<uuid:pk>/ — Lead point detail (gifts, vouchers, points).
  - Auth required. Response: `{ "business": {...}, "gifts": [...], "points": <int>, "vouchers": [...] }`.

- GET /api/client/voucher/ — List active vouchers for current user.

- POST /api/client/voucher/claim/<business_slug>/<gift_pk>/ — Claim a gift (consumes points).
  - Auth required. Returns created voucher and updated lead point.

- POST /api/client/redeem/ — Redeem a points request by `redeem_code`.
  - Body: `{ "redeem_code": "ABC123" }`
  - Success: 200 OK with `lead_point` data.

**Business & Branch Products**
- GET /api/client/business/<slug>/ — Business summary including branches, gifts, vouchers and logo.
  - Response includes `business`, `lead_point`, `gifts`, `vouchers`, `branches`.

Note: the repository contains a `BranchProductsView` for listing products by business+branch but it is not exposed via the `client` router by default — tests may call the view directly.

**Orders**
- POST /api/client/orders/create/ — Create an order.
  - Auth required.
  - Body (JSON):
    {
      "branch_pk": "<branch-uuid>",
      "items": [ { "branch_product_id": "<bp-uuid>", "quantity": 2 } ],
      "order_type": "delivery" | "pickup",
      "total_price": "12.50",        # optional; validated against computed subtotal
      "shipping_address": { ... },    # required when `order_type` == "delivery"
      "notes": "Please ring the bell"
    }
  - On success: 201 Created with `Order` representation:
    {
      "id": "<order-uuid>",
      "order_type": "delivery",
      "branch": "<branch-uuid>",
      "client": "<client-uuid>",
      "order_details": { "items": [{ "name": "Coffee", "quantity": 2, "price": "5.00" }] },
      "cost_details": { "subtotal": "10.00" },
      "total_price": "10.00",
      "created_at": "2026-05-09T12:34:56Z",
      "address": { "id": "<addr-uuid>", "address": {...}, "created_at": "...", "last_use_at": "..." },
      "status": "pending",
      "notes": "Please ring the bell"
    }

Status values: `pending`, `confirmed`, `preparing`, `ready_for_pickup`, `out_for_delivery`, `delivered`, `cancelled`, `refunded`.

Validation rules and error cases (examples):
- Missing branch or branch not active -> 400 with errors: `{ "errors": { "branch_pk": ["Branch not found"] }, "message": "Branch not found" }`.
- Items missing or invalid -> 400 with `items` field in `errors`.
- For delivery orders, missing `shipping_address` -> 400 with `shipping_address` field error.
- If provided `total_price` does not match computed subtotal -> 400 with `total_price` field including `expected` and `provided` details.

**Shipping Addresses (CRUD)**
The shipping address endpoints are registered with a router under `/api/client/shipping-addresses/`.
- GET `/api/client/shipping-addresses/` — list user's addresses.
- POST `/api/client/shipping-addresses/` — create (body: `address` JSON).
- GET `/api/client/shipping-addresses/<uuid:pk>/` — retrieve (updates `last_use_at`).
- PUT/PATCH `/api/client/shipping-addresses/<uuid:pk>/` — update.
- DELETE `/api/client/shipping-addresses/<uuid:pk>/` — delete.

Response schema for address:
```
{ "id": "<uuid>", "address": { ... }, "created_at": "...", "last_use_at": "..." }
```

**Error responses (standardized shape)**
All client API errors use a consistent JSON shape produced by the `client.api_utils` helpers:

```
{
  "errors": { "<field>": ["message", ...], "non_field_errors": [...] },
  "message": "Human readable summary (optional)",
  "code": "optional_machine_code"
}
```

Examples:
- Validation error for missing redeem code:
```
{ "errors": { "redeem_code": ["Redeem code is required"] }, "message": "Redeem code is required", "code": "validation_error" }
```

**Localization / i18n**
- Error messages and some response strings use Django translation (`gettext`). The API reads the request language and returns localized messages when translations are available.

**Notes & Implementation pointers**
- Base path in the project is `/api/client/` (see [main/main/urls.py](main/main/urls.py)).
- Authentication uses JWT (SimpleJWT). Use the `token`/`refresh_token` returned by `login`/`register`.
- `Order.total_price` is returned as a string to avoid JSON decimal issues.

If you want, I can:
- Add this doc to the project README and expose it at a small HTML page.
- Add example cURL commands for each endpoint.
