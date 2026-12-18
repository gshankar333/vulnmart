# VulnMart REST API Contract — v1

| | |
|---|---|
| **API version** | 1.0.0 |
| **Base URL** | `http://127.0.0.1:5000/api/v1` |
| **Format** | JSON (`application/json`, UTF-8) unless stated otherwise |
| **Machine-readable spec** | [`openapi.yaml`](openapi.yaml) (OpenAPI 3.0.3) |
| **Status** | Published contract for the VulnMart web client and partner integrations |

> ⚠ **Training note.** This contract describes the *intended* behaviour of the API, the way a product team would write it. The implementation deliberately does **not** honour many of these rules — the gaps between this document and the code are the vulnerabilities. Endpoints that exist in the code but are missing from this contract (legacy `v0`, internal, debug) are part of the exercise: see [`VULNERABILITIES.md`](VULNERABILITIES.md) after you have tried to find them yourself.

---

## 1. Conventions

### 1.1 Authentication

Protected endpoints require a JSON Web Token obtained from `POST /auth/login` or `POST /auth/register`.

```
Authorization: Bearer <jwt>
```

| Claim | Type | Description |
|---|---|---|
| `id` | integer | User ID |
| `username` | string | Username |
| `role` | string | `user`, `support` or `admin` |
| `iat` | integer | Issued-at (Unix seconds) |

Tokens are signed with **HS256**. Clients must treat the token as opaque.

Some administrative export endpoints also accept a server-to-server key:

```
X-Admin-Key: <admin api key>
```

### 1.2 Auth levels used in this document

| Label | Meaning |
|---|---|
| **Public** | No authentication |
| **User** | Any valid JWT |
| **Owner** | Valid JWT **and** the resource must belong to the caller |
| **Admin** | Valid JWT with `role = admin` |

### 1.3 Errors

All errors use the same envelope:

```json
{ "error": "Human readable message" }
```

| Status | Meaning |
|---|---|
| `400` | Validation failed / malformed body |
| `401` | Missing or invalid token / bad credentials |
| `403` | Authenticated but not allowed |
| `404` | Resource not found |
| `500` | Unexpected server error |

### 1.4 Pagination

List endpoints accept `limit` (default `20`/`50`, **maximum `100`**) and `offset` (default `0`).

### 1.5 Money

All amounts are decimal numbers in USD with 2 decimal places. Quantities are positive integers.

---

## 2. Data models

### 2.1 User (private view — returned to the owner)

| Field | Type | Notes |
|---|---|---|
| `id` | integer | |
| `username` | string | 3–32 chars, unique |
| `email` | string (email) | unique |
| `role` | string | read-only |
| `balance` | number | read-only, wallet balance |
| `full_name` | string | |
| `phone` | string | |
| `address` | string | |
| `credit_card` | string | Should be returned masked, e.g. `**** **** **** 1111` |
| `avatar` | string (URL) | |
| `created_at` | string (datetime) | |

### 2.2 UserPublic (returned for other users)

| Field | Type |
|---|---|
| `id` | integer |
| `username` | string |
| `avatar` | string |

### 2.3 Product

| Field | Type | Notes |
|---|---|---|
| `id` | integer | |
| `name` | string | |
| `description` | string | Plain text |
| `price` | number | |
| `stock` | integer | |
| `image_url` | string | |
| `reviews` | Review[] | Only on `GET /products/{id}` |

### 2.4 Review

| Field | Type | Notes |
|---|---|---|
| `id` | integer | |
| `product_id` | integer | |
| `user_id` | integer | Set by server from token |
| `username` | string | Set by server from token |
| `rating` | integer | 1–5 |
| `comment` | string | Plain text, max 1000 chars |
| `created_at` | string (datetime) | |

### 2.5 Order

| Field | Type | Notes |
|---|---|---|
| `id` | integer | |
| `user_id` | integer | |
| `product_id` | integer | |
| `product_name` | string | |
| `quantity` | integer | ≥ 1 |
| `unit_price` | number | Server-side catalogue price |
| `total` | number | |
| `coupon` | string \| null | |
| `status` | string | `placed`, `processing`, `shipped`, `delivered`, `refunded` |
| `shipping_address` | string | |
| `shipping_eta` | string \| null | From carrier |
| `carrier_note` | string \| null | From carrier, plain text |
| `created_at` | string (datetime) | |

### 2.6 Coupon

| Field | Type |
|---|---|
| `code` | string |
| `discount` | number (percent) |

---

## 3. Endpoints

### 3.1 Authentication

#### `POST /auth/register` — Public

Create an account and receive a token.

Request:

```json
{
  "username": "alice",
  "email": "alice@example.com",
  "password": "S3cure!pass",
  "full_name": "Alice Anders",
  "phone": "+1-555-0101"
}
```

| Field | Required | Rules |
|---|---|---|
| `username` | yes | 3–32 chars, `[a-zA-Z0-9_]` |
| `email` | yes | valid email |
| `password` | yes | ≥ 12 chars, mixed classes |
| `full_name`, `phone`, `address` | no | |

Only the fields above are accepted; any other field must be ignored.

Response `201`:

```json
{ "message": "Registered", "token": "<jwt>", "user": { "...": "User (private view)" } }
```

Errors: `400` missing/invalid fields, duplicate username or email.

---

#### `POST /auth/login` — Public

Request:

```json
{ "username": "alice", "password": "S3cure!pass" }
```

Response `200`:

```json
{ "token": "<jwt>", "user": { "...": "User (private view)" } }
```

Errors: `401` `{"error": "Invalid username or password"}` — the same message for unknown user and wrong password. Repeated failures are rate-limited (5/min/IP) and lock the account after 10 attempts.

---

#### `POST /auth/logout` — User

Invalidates the current token server-side.

Response `200`: `{ "message": "Logged out" }`

---

#### `POST /auth/forgot-password` — Public

Request: `{ "email": "alice@example.com" }`

Response `200` (always, whether or not the email exists):

```json
{ "message": "A 4-digit reset code has been sent to your email" }
```

The code expires after 10 minutes and allows 5 attempts.

---

#### `POST /auth/reset-password` — Public

Request:

```json
{ "email": "alice@example.com", "code": "4821", "new_password": "N3w!password" }
```

Response `200`: `{ "message": "Password updated" }` — the code is consumed.
Errors: `400` `{"error": "Invalid code"}`.

---

### 3.2 Users

#### `GET /users/me` — User

Returns the caller's **User (private view)**.

#### `PUT /users/me` — User

Update own profile. Allowed fields: `full_name`, `email`, `phone`, `address`, `credit_card`, `password`. `role`, `is_admin` and `balance` are **read-only**.

Request:

```json
{ "full_name": "Alice A.", "phone": "+1-555-0111" }
```

Response `200`: updated User (private view).

#### `GET /users` — Admin

List users. Query: `limit` (≤ 100), `offset`.
Response `200`: `User[]`.

#### `GET /users/{id}` — Owner or Admin

Response `200`: User (private view) when the caller is the owner or an admin, otherwise `403`.

#### `DELETE /users/{id}` — Admin

Response `200`: `{ "message": "User 4 deleted" }`

#### `POST /users/me/avatar` — User

`multipart/form-data` with part `file`. Accepted types: `image/png`, `image/jpeg` (≤ 2 MB). The server generates the stored file name.

Response `200`:

```json
{ "message": "Avatar uploaded", "url": "/uploads/3f2a9c.png" }
```

---

### 3.3 Wallet

#### `POST /wallet/transfer` — User

Send money from **your own** wallet to another user.

Request:

```json
{ "to_user_id": 3, "amount": 25.00 }
```

| Field | Rules |
|---|---|
| `to_user_id` | existing user, not the caller |
| `amount` | > 0, ≤ caller balance |

Response `200`:

```json
{ "message": "Transfer complete", "from_user_id": 2, "to_user_id": 3, "amount": 25.0, "new_balance": 475.0 }
```

---

### 3.4 Products & reviews

#### `GET /products` — Public

| Query | Type | Default | Notes |
|---|---|---|---|
| `search` | string | `""` | Substring match on name |
| `sort` | enum | `id` | `id`, `name`, `price` |
| `limit` | integer | `20` | ≤ 100 |

Response `200`:

```json
{ "products": [ { "id": 1, "name": "Mechanical Keyboard", "price": 89.99, "...": "..." } ] }
```

Hidden / unreleased products are never returned.

#### `GET /products/{id}` — Public

Response `200`: Product with `reviews`. Hidden products return `404`.

#### `POST /products` — Admin

Request:

```json
{ "name": "Desk Lamp", "description": "LED", "price": 24.99, "stock": 30, "image_url": "/img/box.svg" }
```

Response `201`: `{ "id": 8, "message": "Product created" }`

#### `PUT /products/{id}` — Admin

Partial update of `name`, `description`, `price`, `stock`, `image_url`, `is_hidden`. Response `200`: Product.

#### `POST /products/{id}/reviews` — User

Request:

```json
{ "rating": 5, "comment": "Great product" }
```

`user_id` and `username` are taken from the token. Response `201`: `{ "id": 12, "message": "Review added" }`

#### `DELETE /products/reviews/{reviewId}` — Owner or Admin

Response `200`: `{ "message": "Review deleted" }`

#### `POST /products/import-image` — Admin

Fetch a product image from a public HTTPS URL on an allow-listed CDN.

Request: `{ "url": "https://cdn.example.com/lamp.png" }`

Response `200`:

```json
{ "url": "https://cdn.example.com/lamp.png", "content_type": "image/png", "size": 18233, "data_uri": "data:image/png;base64,..." }
```

---

### 3.5 Orders

#### `POST /orders` — User

Request:

```json
{ "product_id": 1, "quantity": 2, "coupon": "WELCOME10", "shipping_address": "12 Maple St" }
```

| Field | Rules |
|---|---|
| `product_id` | existing, visible product |
| `quantity` | integer 1–10, ≤ stock |
| `coupon` | optional; each code can be used once per user and up to `max_uses` overall |

Price is always taken from the catalogue. The total is debited from the wallet; insufficient balance → `400`.

Response `201`: Order.

#### `GET /orders` — User

Returns the caller's orders, newest first. Response `200`: `Order[]`.

#### `GET /orders/{id}` — Owner or Admin

Response `200`: Order (plus `username`, `email`, `phone` of the buyer). Otherwise `403`/`404`.

#### `POST /orders/{id}/refund` — Owner

Allowed once, only for orders in `placed` or `delivered` state. The amount is credited to the buyer's wallet.

Response `200`: `{ "message": "Refund issued", "amount": 89.99 }`

#### `POST /orders/{id}/shipping-quote` — Owner

Requests a quote from the configured carrier and stores `shipping_eta` and `carrier_note` on the order.

Response `200`:

```json
{
  "order_id": 1,
  "provider": "https://carrier.example.com/quote",
  "quote": { "carrier": "FastShip", "cost": 7.99, "eta": "3-5 business days", "status": "processing", "carrier_note": "..." }
}
```

#### `GET /invoices/download?file=invoice_{orderId}.txt` — Owner

Returns `text/plain` invoice for one of the caller's orders.

---

### 3.6 Coupons

#### `GET /coupons` — Admin

Response `200`: `Coupon[]`.

---

### 3.7 Integrations

#### `GET /integrations/shipping` — Admin

Response `200`: `{ "provider_url": "https://carrier.example.com/quote" }`

#### `PUT /integrations/shipping` — Admin

Request: `{ "provider_url": "https://carrier.example.com/quote" }` — must be an HTTPS URL on the partner allow-list.

#### Carrier callback contract (outbound)

VulnMart calls the carrier with:

```http
POST {provider_url}
Content-Type: application/json

{ "order_id": 1, "address": "12 Maple St, Springfield" }
```

and expects:

```json
{ "carrier": "string", "cost": 7.99, "eta": "string ≤ 64 chars", "status": "processing|shipped", "carrier_note": "plain text ≤ 500 chars" }
```

Responses that do not match this schema must be rejected.

---

### 3.8 Cart & greeting cards

#### `GET /cart` — Public (cookie)

Returns the cart held in the `cart` cookie. Response `200`: `{ "items": [ { "id": 1, "qty": 2 } ] }`

#### `POST /cart` — Public

Request `{ "items": [ { "id": 1, "qty": 2 } ] }`. Sets the `cart` cookie. Response `200`: same body.

#### `POST /greeting-card` — User

Request:

```json
{ "recipient": "Bob", "message": "Happy birthday!" }
```

Response `200`: `{ "html": "<div class='card'>...</div>" }` — recipient and message are HTML-escaped.

---

### 3.9 Administration

#### `GET /admin/stats` — Admin

Response `200`: `{ "users": 5, "orders": 5, "products": 7, "revenue": 736.94 }`

#### `GET /admin/users/export` — Admin or `X-Admin-Key`

Response `200` `text/csv` — one row per user. Sensitive columns (password, SSN, card) are excluded.

#### `POST /admin/system/ping` — Admin

Request: `{ "host": "10.0.0.5" }` — hostname or IPv4 only.
Response `200`: `{ "command": "ping -c 1 10.0.0.5", "stdout": "...", "stderr": "", "returncode": 0 }`

#### `POST /admin/config/import` — Admin

Body: `application/x-yaml` containing simple key/value settings.
Response `200`: `{ "message": "Configuration imported", "parsed": "{...}" }`

#### `POST /admin/db/reset` — Admin

Resets the database to seed data. Response `200`.

---

## 4. Endpoint summary

| Method | Path | Auth |
|---|---|---|
| POST | `/auth/register` | Public |
| POST | `/auth/login` | Public |
| POST | `/auth/logout` | User |
| POST | `/auth/forgot-password` | Public |
| POST | `/auth/reset-password` | Public |
| GET | `/users/me` | User |
| PUT | `/users/me` | User |
| GET | `/users` | Admin |
| GET | `/users/{id}` | Owner/Admin |
| DELETE | `/users/{id}` | Admin |
| POST | `/users/me/avatar` | User |
| POST | `/wallet/transfer` | User |
| GET | `/products` | Public |
| GET | `/products/{id}` | Public |
| POST | `/products` | Admin |
| PUT | `/products/{id}` | Admin |
| POST | `/products/{id}/reviews` | User |
| DELETE | `/products/reviews/{reviewId}` | Owner/Admin |
| POST | `/products/import-image` | Admin |
| POST | `/orders` | User |
| GET | `/orders` | User |
| GET | `/orders/{id}` | Owner/Admin |
| POST | `/orders/{id}/refund` | Owner |
| POST | `/orders/{id}/shipping-quote` | Owner |
| GET | `/invoices/download` | Owner |
| GET | `/coupons` | Admin |
| GET | `/integrations/shipping` | Admin |
| PUT | `/integrations/shipping` | Admin |
| GET | `/cart` | Public |
| POST | `/cart` | Public |
| POST | `/greeting-card` | User |
| GET | `/admin/stats` | Admin |
| GET | `/admin/users/export` | Admin / key |
| POST | `/admin/system/ping` | Admin |
| POST | `/admin/config/import` | Admin |
| POST | `/admin/db/reset` | Admin |

## 5. Changelog

| Version | Date | Notes |
|---|---|---|
| 1.0.0 | 2026-12-18 | First published contract. `/api/v0` is deprecated and **has been decommissioned**. |
