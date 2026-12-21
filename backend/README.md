# OPTIVA TECHNOLOGIES
### **EXPERIENCE BEYOND REALITY.**

A full-stack, database-driven spatial computing e-commerce platform built with **Python, Django 5, Django REST Framework, Three.js, Google `<model-viewer>`, GSAP ScrollTrigger, Bootstrap 5, and Chart.js**.

---

## Features Implemented

- **Cinematic Apple Vision Pro-Inspired Frontend**: Animated OPTIVA logo, full-screen hero with background video/image support, live interactive 3D flagship stage, sticky scroll-controlled exploded optical sequence (`home_cinema.js`), glassmorphism UI, smooth GSAP reveals, and responsive layout.
- **Complete Database-Driven E-Commerce**: Product categories, search, advanced filtering & sorting, side-by-side comparison matrix, verified reviews & ratings, shopping bag, wishlist, promo coupons (`OPTIVA10`, `BEYOND5000`), checkout, order confirmation, order tracking timeline, purchase history, and printable tax invoice.
- **Interactive 3D Product Studio & Media Studio**: Sculpted PBR Three.js models for 6 hardware archetypes (`headset`, `glasses`, `audio`, `band`, `dock`, `ring`) with 360° orbit, zoom, finish swatches, camera presets, hotspots & fullscreen. Admins can upload multiple images, demo videos, 360° frame sequences, `.glb`/`.gltf` 3D models (rendered via `<model-viewer>`), and homepage hero videos/banners.
- **OPTIVA AI Assistant**: Real **Google Gemini** and **OpenAI** REST integrations secured via `.env` with automatic fallback to an intelligent catalog-backed engine, Web Speech API voice input, natural-language budget search, product cards, and conversation reset.
- **Indian Payment Gateway (Razorpay) + COD**: Server-side Razorpay order creation, constant-time HMAC-SHA256 payment & webhook verification, refund management, and Cash on Delivery fallback. Zero raw card data stored.
- **Authentication & Security**: Registration, login (username or email), logout, password reset flow, email verification tokens, profile & address management, CSRF/XSS protection, PBKDF2/Argon2 password hashing, DRF rate limiting, RBAC decorators, and strict file upload validators.
- **Admin Control Center & Analytics**: Live KPI dashboard, monthly revenue & category sales charts (Chart.js), low-stock alerts, order/payment/refund/coupon/customer/content CRUD, and 30-day traffic & conversion analytics.
- **Production Deployment Ready**: PostgreSQL support via `DATABASE_URL` or `POSTGRES_*`, optional Cloudinary & Amazon S3 media storage, WhiteNoise static serving, `Procfile`, and `render.yaml`.

---

## Demo Accounts (Seeded)

| Role | Username | Password |
| :--- | :--- | :--- |
| **Admin / Control Center** | `admin` | `OptivaAdmin@2026` |
| **Customer** | `aarav` | `OptivaUser@2026` |

**Active Coupons:**
- `OPTIVA10` — 10% off orders above ₹10,000 (max ₹15,000)
- `BEYOND5000` — Flat ₹5,000 off orders above ₹50,000

---

## Windows CMD Installation & Run Instructions

```cmd
cd "c:\opevaa - project\optiva"

:: 1. (Optional) Create & activate virtual environment
python -m venv venv
venv\Scripts\activate

:: 2. Install dependencies
pip install -r requirements.txt

:: 3. Configure environment variables
copy .env.example .env

:: 4. Run database migrations
python manage.py migrate

:: 5. Seed original OPTIVA products, studio visuals, coupons & accounts
python manage.py seed_optiva

:: 6. Start the development server
python manage.py runserver
```

Open your browser at: **http://127.0.0.1:8000/**

- Admin Control Center: **http://127.0.0.1:8000/dashboard/**
- Media Studio: **http://127.0.0.1:8000/media-studio/**
- Analytics Dashboard: **http://127.0.0.1:8000/dashboard/analytics/**
- REST API: **http://127.0.0.1:8000/api/products/**

---

## External API Configuration (`.env`)

### 1. Razorpay (Indian Payments)
```env
RAZORPAY_KEY_ID=rzp_test_xxxxxxxx
RAZORPAY_KEY_SECRET=your_razorpay_secret
RAZORPAY_WEBHOOK_SECRET=your_webhook_secret
```
Configure your Razorpay Webhook URL to: `https://your-domain.com/payments/webhook/razorpay/`

### 2. OPTIVA AI Assistant (Gemini or OpenAI)
```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.0-flash

# Optional OpenAI fallback:
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
```
If neither key is set, OPTIVA automatically uses its built-in database-backed smart concierge.

### 3. PostgreSQL & Cloud Media Storage
```env
DATABASE_URL=postgresql://user:password@host:5432/optiva_db
STORAGE_BACKEND=cloudinary   # local | cloudinary | s3
CLOUDINARY_CLOUD_NAME=...
CLOUDINARY_API_KEY=...
CLOUDINARY_API_SECRET=...
```

---

## Running Automated Tests

```cmd
python manage.py check
python manage.py test apps.core.tests
```

---

## Deployment (Render / Railway)

1. Push the `optiva/` folder to GitHub.
2. **Render**: Use the included `render.yaml` Blueprint (auto-creates PostgreSQL + Web Service).
3. **Railway**: Connect the repo; Railway automatically uses `Procfile` (`release` migrates & collects static files, `web` launches Gunicorn).
4. Set environment variables (`DEBUG=False`, `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, Razorpay & AI keys).
