# OPTIVA TECHNOLOGIES
### **EXPERIENCE BEYOND REALITY.**

OPTIVA is a luxury spatial computing ecosystem combining a cinematic e-commerce web platform, an installable **OPTIVA OS** web workspace, a token-authenticated REST API, and a cross-platform **React Native / Expo** mobile application for Android and iOS.

---

## Repository Structure

```text
/
├── backend/        # Python / Django 5 backend, brand website, OPTIVA OS & REST APIs
├── mobile/         # React Native (Expo SDK 58 + TypeScript) Android & iOS app
├── scripts/        # PowerShell helpers for local dev, Cloudflare tunnel, testing & backup
├── .gitignore
└── README.md
```

---

## Technology Stack

### Backend (`/backend`)
- **Framework:** Python 3.13, Django 5.2, Django REST Framework (`TokenAuthentication` + `SessionAuthentication`)
- **Databases:** SQLite (local development), Managed MySQL (`mysqlclient`, `utf8mb4` + SSL), or PostgreSQL (`psycopg`)
- **Static & Media:** WhiteNoise static serving, HTTP `206` byte-range video streaming, local/Persistent Disk, Cloudinary, or Amazon S3
- **Payments & AI:** Razorpay REST integration (HMAC-SHA256 verification + webhook + COD fallback) and Gemini / OpenAI AI assistant with catalog-backed fallback
- **Production Server:** Gunicorn + `/healthz/` database health check endpoint + `build.sh` + `render.yaml`

### Mobile (`/mobile`)
- **Framework:** React Native `0.88`, Expo SDK `58`, React `19`, TypeScript `6`
- **Features:** Branded splash screen, secure login/registration (`expo-secure-store`), personalized dashboard, Vision device pairing, 3D spatial workspace, Virtual Cinema (`expo-video`), store & cart/checkout, AI concierge, Cloud Vault (`expo-document-picker`), notifications (`expo-notifications`), and Dark/Light themes
- **Builds:** EAS Build profiles for Android APK, Google Play AAB, and Apple App Store IPA

---

## Local Installation & Development

### 1. Backend (`/backend`)
```cmd
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_optiva
python manage.py runserver 127.0.0.1:8000
```
- Brand Website: `http://127.0.0.1:8000/`
- OPTIVA OS Web App: `http://127.0.0.1:8000/app/`
- Admin Control Center: `http://127.0.0.1:8000/dashboard/`
- Media Studio: `http://127.0.0.1:8000/media-studio/`
- Health Check: `http://127.0.0.1:8000/healthz/`

### 2. Mobile App (`/mobile`)
```cmd
cd mobile
npm install
copy .env.example .env
npx tsc --noEmit
npx expo start --clear
```
- For Android Emulator: `EXPO_PUBLIC_API_URL=http://10.0.2.2:8000`
- For a physical iPhone/Android on the same network or tunnel: set `EXPO_PUBLIC_API_URL` to your LAN or HTTPS backend URL, then restart Expo with `--clear`.

---

## Environment Variables (Examples Only — Never Commit Real Secrets)

### Backend (`backend/.env.example`)
```env
SECRET_KEY=replace-with-a-long-random-secret-key
DEBUG=False
ALLOWED_HOSTS=your-service.onrender.com,localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=https://your-service.onrender.com
SITE_URL=https://your-service.onrender.com

# Managed MySQL or PostgreSQL (leave empty for local SQLite)
DATABASE_URL=mysql://USER:PASS@HOST:3306/DBNAME
MYSQL_SSL=True

# Reverse proxy / tunnel
ALLOW_CLOUDFLARE_QUICK_TUNNEL=False
USE_X_FORWARDED_HOST=True

# Media storage: local | cloudinary | s3
STORAGE_BACKEND=local
SERVE_MEDIA_IN_PROD=True
MEDIA_ROOT=/var/data/media

# Optional integrations
RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
RAZORPAY_WEBHOOK_SECRET=
AI_PROVIDER=gemini
GEMINI_API_KEY=
OPENAI_API_KEY=
```

### Mobile (`mobile/.env.production.example`)
```env
EXPO_PUBLIC_API_URL=https://your-service.onrender.com
```

---

## Deployment Preparation Notes (Render)

1. The backend is configured via `backend/render.yaml` and `backend/build.sh` using **`config.wsgi:application`** and health check path **`/healthz/`**.
2. Set `DEBUG=False`, a strong random `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and `SITE_URL` in Render Dashboard.
3. **Media persistence:** Render container disks are ephemeral. Attach a **Render Persistent Disk** at `/var/data/media` (with `SERVE_MEDIA_IN_PROD=True`) or configure **Cloudinary / S3 / R2** object storage before live uploads.
4. **Database safety:** Export a backup before migrating local data (`scripts/backup_optiva_data.ps1` produces a portable JSON fixture preserving users, password hashes, products, orders, and app records).
5. **Mobile store builds:** Update `mobile/eas.json` and `mobile/app.json` with your final production HTTPS URL and real App Store / Play Store identifiers before running `eas build`.

---

## Security Policy

- Never commit `.env` files, `db.sqlite3`, backups, signing keys (`.jks`, `.keystore`, `.p8`, `.p12`), or `google-play-key.json`.
- `.gitignore` rules are configured at the repository root, `/backend`, and `/mobile`.
