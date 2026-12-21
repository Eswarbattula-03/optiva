# OPTIVA — API Reference

Authentication:
- **Web:** Session cookie + CSRF token
- **Mobile REST API:** DRF Token (`Authorization: Token <token>`)
- **Rate Limits:** `anon: 120/minute`, `user: 300/minute`, `assistant: 30/minute`, `auth: 20/minute`

## Core & Health
| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| `GET` | `/healthz/` | Public | Relational DB + optional MongoDB health JSON |
| `GET` | `/privacy/` | Public | Privacy Policy page |
| `GET` | `/terms/` | Public | Terms & Conditions page |

## Catalog, Cart & Web Assistant APIs
| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| `GET` | `/api/products/` | Public | Paginated product listing & filtering |
| `GET` | `/api/categories/` | Public | Product categories |
| `GET` | `/api/cart/summary/` | Public/Session | Current cart summary |
| `POST` | `/api/assistant/chat/` | Public/Session | AI chat (`ok`, `conversation_id`, `reply`, `provider`, `suggested_products`) |
| `POST` | `/api/assistant/reset/` | Public/Session | Reset active AI conversation |

## Mobile REST API (`/api/mobile/`)
| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| `POST` | `/api/mobile/auth/login/` | Public | Email/username login → returns token + user |
| `POST` | `/api/mobile/auth/register/` | Public | Account creation → returns token + user (`201`) |
| `POST` | `/api/mobile/auth/logout/` | Token | Revoke auth token |
| `GET`/`PATCH` | `/api/mobile/auth/me/` | Token | Retrieve/update profile & preferences |
| `GET` | `/api/mobile/dashboard/` | Token | Home dashboard, devices, featured products, meetings |
| `GET`/`POST` | `/api/mobile/devices/` | Token | List or pair OPTIVA Vision hardware |
| `POST`/`DELETE` | `/api/mobile/devices/<pk>/` | Token | Toggle/calibrate or remove device |
| `GET`/`POST` | `/api/mobile/workspace/` | Token | List or create spatial workspace windows |
| `PATCH`/`DELETE` | `/api/mobile/workspace/<pk>/` | Token | Update or delete workspace window |
| `GET` | `/api/mobile/cinema/` | Public | Brand film + product demo videos |
| `GET` | `/api/mobile/products/` | Public | Product search & category filtering |
| `GET`/`POST` | `/api/mobile/cart/` | Token | View, add, or remove cart items |
| `POST` | `/api/mobile/checkout/` | Token | Place order (COD / Razorpay pending) |
| `GET` | `/api/mobile/orders/` | Token | Customer order history |
| `GET`/`POST` | `/api/mobile/cloud/` | Token | List or upload Cloud Vault files (validated extension/size) |
| `DELETE` | `/api/mobile/cloud/<pk>/` | Token | Delete Cloud Vault file |
| `POST` | `/api/mobile/assistant/chat/` | Public/Token | Mobile AI chat (`ok`, `reply`, `provider`, `suggested_products`; accepts optional `conversation_id`) |

## Payments & Webhooks
| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| `GET` | `/payments/checkout/<order_number>/` | Session | Razorpay checkout |
| `POST` | `/payments/verify/<order_number>/` | Session + CSRF | HMAC-SHA256 payment verification |
| `POST` | `/payments/webhook/razorpay/` | HMAC Signature | Razorpay webhook sync (`400` on invalid signature) |
