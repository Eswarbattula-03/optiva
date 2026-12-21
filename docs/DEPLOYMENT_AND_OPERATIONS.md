# OPTIVA — Production Deployment, Database & Operations Guide

## 1. Architecture Overview
- **Backend:** Django 5.2 + Django REST Framework (`backend/`)
- **WSGI / ASGI:** `config.wsgi:application` / `config.asgi:application`
- **App Server:** Gunicorn (`--workers 2 --timeout 120`)
- **Static Files:** WhiteNoise (`CompressedManifestStaticFilesStorage`)
- **Primary Relational DB (Production):** Managed PostgreSQL (`DATABASE_URL`, `POSTGRES_SSLMODE=require`, `CONN_MAX_AGE=60`)
- **Secondary Document DB:** MongoDB Atlas M0 (`optiva`, AWS Mumbai `ap-south-1`, synchronous PyMongo + background daemon `ThreadPoolExecutor`)
- **Local Dev DB:** SQLite (`db.sqlite3`, untouched archive)
- **Mobile App:** React Native + Expo SDK 58 (`mobile/`, bundle ID `tech.optiva.app`)
- **Hosting Target:** Render (`render.yaml` at monorepo root and `backend/render.yaml`)

---

## 2. Render Blueprint Deployment Steps
1. Open [Render Dashboard](https://dashboard.render.com/) → **New → Blueprint**.
2. Connect repository `https://github.com/Eswarbattula-03/optiva` (branch: `main`).
3. Render detects `render.yaml` (`rootDir: backend`, `optiva-postgres` DB, `optiva-technologies` Web Service).
4. Set secret/sync-false environment variables (see Section 3).
5. Copy Render's **Outbound IP addresses** from the Web Service → **Connect** tab and allow them in **MongoDB Atlas → Network Access** (avoid `0.0.0.0/0` unless explicitly accepted).
6. Trigger deploy; verify `GET https://<your-render-url>/healthz/` returns HTTP `200` with `"database": "connected"` and `"mongodb": {"configured": true, "connected": true}`.

Build & Start commands:
- **Build:** `bash build.sh` (installs `requirements.txt`, runs `collectstatic --noinput`, runs `check --deploy --fail-level ERROR`)
- **Start:** `python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --access-logfile - --error-logfile -`
- **Health Check:** `/healthz/`

---

## 3. Environment Variables
Reference template: `backend/.env.production.example` (never commit real values).

| Variable | Purpose | Production Value |
|---|---|---|
| `DEBUG` | Disable debug tracebacks | `False` |
| `SECRET_KEY` | Django crypto secret (50+ random chars) | Auto-generated in Render |
| `ALLOWED_HOSTS` | Accepted hostnames (comma-separated) | `<service>.onrender.com` |
| `CSRF_TRUSTED_ORIGINS` | Trusted HTTPS origins | `https://<service>.onrender.com` |
| `SITE_URL` | Canonical public URL | `https://<service>.onrender.com` |
| `DATABASE_URL` | PostgreSQL connection string | Injected from `optiva-postgres` |
| `POSTGRES_SSLMODE` | PostgreSQL TLS mode | `require` |
| `MONGODB_URI` | Atlas SRV URI | Secret in Render Dashboard |
| `MONGODB_DB_NAME` | Atlas database name | `optiva` |
| `MONGODB_TIMEOUT_MS` | PyMongo selection/connect/socket timeout | `5000` |
| `MONGODB_ASYNC_LOGGING` | Non-blocking background MongoDB writes | `True` |
| `SECURE_SSL_REDIRECT` | Redirect HTTP → HTTPS (`/healthz/` exempt) | `True` |
| `SESSION_COOKIE_SECURE` | HTTPS-only session cookie | `True` |
| `CSRF_COOKIE_SECURE` | HTTPS-only CSRF cookie | `True` |
| `ALLOW_CLOUDFLARE_QUICK_TUNNEL` | Disable ephemeral dev tunnels | `False` |
| `STORAGE_BACKEND` | `local` / `cloudinary` / `s3` | `local` (or `cloudinary`/`s3` for persistence) |
| `SERVE_MEDIA_IN_PROD` | Serve tracked catalog/brand-film media | `True` |
| `RAZORPAY_KEY_ID` / `SECRET` / `WEBHOOK_SECRET` | Indian payments (optional) | Secret in Render Dashboard |
| `AI_PROVIDER` / `GEMINI_API_KEY` / `OPENAI_API_KEY` | AI concierge (falls back to DB catalog engine) | `gemini` + secret key |
| `EMAIL_*` | SMTP transactional email | Secret in Render Dashboard |

---

## 4. Database Architecture
- **PostgreSQL (Authoritative Relational Store — 42 tables):** Users, password hashes, auth tokens, profiles, addresses, categories, products, galleries, 3D models, carts, wishlists, coupons, orders, payments, refunds, reviews, OPTIVA OS devices, spatial workspace windows, cloud metadata, meeting rooms, `SiteAnalytics`, `AIConversation`, `AIMessage`.
- **MongoDB Atlas (Document Event Store — 4 collections, non-blocking & failure-isolated):**
  - `ai_conversations` (indexes: `idx_ai_conv_session` unique sparse, `idx_ai_conv_user_updated`, `idx_ai_conv_created`)
  - `ai_interactions` (indexes: `idx_ai_int_conv_time`, `idx_ai_int_user_time`, `idx_ai_int_provider`, `idx_ai_int_event_key` unique sparse)
  - `user_activity_events` (indexes: `idx_act_type_time`, `idx_act_user_time`, `idx_act_created`, `idx_act_event_key` unique sparse)
  - `analytics_events` (indexes: `idx_an_type_time`, `idx_an_path_time`, `idx_an_created`, `idx_an_event_key` unique sparse)

### Safe SQLite → PostgreSQL Migration Plan
Verified read-only backup of local SQLite (`415` rows across `42` tables) created outside Git at `C:\opevaa - project\backups\db_backup_pre_phase7.sqlite3` (SHA-256 `A297C1C9CA627DA019FDAC80F6D40EFBAB212CE4536268C6E7F4E2A130F17D91`).

Key existing counts: `auth_user: 3`, `products_category: 5`, `products_product: 8`, `products_productimage: 24`, `orders_order: 6`, `orders_orderitem: 6`, `payments_payment: 6`, `core_herobanner: 1`, `core_testimonial: 4`, `products_review: 4`, `analytics_siteanalytics: 103`, `optiva_app_optivadevice: 3`, `optiva_app_workspacewindow: 3`, `optiva_app_meetingroom: 1`.

**After approval:**
1. Export: `python manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.Permission --indent 2 > optiva_dump.json` (never commit).
2. Migrate target PostgreSQL: `python manage.py migrate --noinput`.
3. Load: `python manage.py loaddata optiva_dump.json` (or run `python manage.py seed_optiva` for a clean catalog without dev users/orders).
4. Run `python manage.py init_mongodb` to confirm Atlas indexes.
5. Verify row counts and login via API; delete temporary `optiva_dump.json`.

---

## 5. Media Storage Strategy
- **Tracked catalog & brand-film assets:** `62` files totaling **`21.81 MB`** (`banners/: 8.56 MB`, `categories/: 2.13 MB`, `products/: 11.12 MB`). Deployed in repo and served with HTTP 206 video byte-range streaming (`apps/core/media_views.py`).
- **Runtime user uploads (`cloud_vault/`, avatars, new Media Studio uploads):** Ephemeral on Render containers. Enable either **Render Persistent Disk** (paid plan, `/var/data/media`, `MEDIA_ROOT=/var/data/media`) or **Cloudinary / AWS S3** (`STORAGE_BACKEND=cloudinary|s3`, uncomment driver in `requirements.txt`).

---

## 6. Monitoring, Backup & Incident Response
- **Health Monitoring:** Configure UptimeRobot / Better Stack / Render Health Check on `GET /healthz/` (alerts on non-200 or `database != "connected"`).
- **PostgreSQL Backups:** Render Starter+ includes automated daily backups; on Free tier export weekly via `pg_dump` to encrypted offline storage.
- **MongoDB Monitoring:** Atlas M0 built-in metrics (Connections, Latency, Storage < 512 MB); run `python manage.py check_mongodb` after networking changes.
- **Error Logging:** Gunicorn stdout/stderr (`--access-logfile - --error-logfile -`) captured in Render Logs; optional Sentry SDK recommended post-launch.
- **Incident Response:**
  1. Check `/healthz/` to isolate PostgreSQL vs MongoDB vs app crash.
  2. MongoDB outages are non-blocking — app stays online; verify Atlas Network Access & `MONGODB_URI`.
  3. Roll back broken deploys in Render Dashboard → **Deploys → Rollback**.
  4. Rotate compromised keys immediately in Render Dashboard and redeploy.

---

## 7. Estimated Recurring Costs (Reference Only)
| Service | Free / Trial Tier | Recommended Production Tier |
|---|---|---|
| Render Web Service | $0 (sleeps after 15m idle) | Starter ~$7/month (always on) |
| Render PostgreSQL | $0 (expires after 30 days) | Basic-256mb ~$6–7/month (persistent) |
| Render Persistent Disk (optional) | N/A | ~$0.25/GB/month (5 GB ≈ $1.25/month) |
| MongoDB Atlas M0 (Mumbai) | $0 (512 MB storage) | M0 free or Flex/M10 when scaling |
| Cloudinary / S3 (optional media) | Free tier available | Pay-as-you-go |
| Apple Developer Program | N/A | $99/year |
| Google Play Developer Account | N/A | $25 one-time |

*(Exact vendor pricing changes over time; confirm in vendor dashboards before purchasing.)*
