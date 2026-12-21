# OPTIVA — Security Audit, Mobile Store Prep & Final Launch Checklist

## 1. Security Audit Summary (Verified)
| Control | Status | Notes |
|---|---|---|
| `DEBUG=False` in production | PASS | Verified via `check --deploy` |
| `SECRET_KEY` env enforcement | PASS | Empty/fallback key raises `ImproperlyConfigured` when `DEBUG=False` |
| `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` | PASS | Dev `localhost`/`127.0.0.1` entries excluded when `DEBUG=False` |
| HTTPS redirect & HSTS | PASS | `SECURE_SSL_REDIRECT=True` (`/healthz/` exempt), HSTS 1 year + subdomains + preload |
| Secure & HttpOnly cookies | PASS | `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`, `SESSION_COOKIE_HTTPONLY=True` |
| Secret / credential hygiene | PASS | Zero hardcoded secrets in GitHub; `.env` and `*.sqlite3` excluded by `.gitignore` |
| MongoDB PII sanitization | PASS | Strips passwords, tokens, secrets, emails, phones, addresses, cards, CVV, signatures, `session_key` |
| MongoDB failure isolation | PASS | Non-blocking background executor; driver outages never crash Django views/APIs |
| Event deduplication | PASS | Unique sparse `event_key` / `session_id` upserts + 2s in-process TTL guard |
| Auth & authorization | PASS | Unauthenticated `/api/mobile/dashboard/` → `401`; `/dashboard/`, `/dashboard/analytics/`, `/media-studio/` → `302` |
| Password hashing | PASS | PBKDF2 default (Argon2/BCrypt supported) |
| Rate limiting | PASS | DRF `AnonRateThrottle` / `UserRateThrottle` (`120/m`, `300/m`, `30/m`, `20/m`) |
| Payment webhook verification | PASS | Invalid Razorpay signature rejected with `400` |
| File upload validation | PASS | Strict extension allowlist & size limits on images, 3D models, and Cloud Vault |
| CORS | N/A (OK) | Server-rendered web + native Expo app (no browser CORS needed unless adding external SPA) |

## 2. Mobile Production Build & Store Checklist (Phases 9–10)
- **App Name:** OPTIVA (`tech.optiva.app`)
- **Version:** `1.0.0` (iOS `buildNumber: "1"`, Android `versionCode: 1`)
- **Expo SDK:** `~58.1.4` / React Native `0.88.2` / TypeScript `~6.0.3`
- **TypeScript Check (`tsc --noEmit` in `optiva_mobile`):** **PASS (0 errors)**
- **EAS Profiles (`mobile/eas.json`):** `development`, `preview` (APK), `production` (Android AAB / iOS IPA)
- **API URL (`app.json` & `eas.json`):** Set to `https://optiva-technologies.onrender.com` (update to final assigned Render HTTPS URL after Phase 6B deploy)
- **Privacy Policy URL:** `https://<production-domain>/privacy/` (verified `200`)
- **Terms & Conditions URL:** `https://<production-domain>/terms/` (verified `200`)
- **Monetization / Subscriptions Audit:** **None implemented** (`0` subscription/IAP/billing models). App sells physical OPTIVA hardware via e-commerce orders (Razorpay / COD). Do not declare in-app subscriptions in App Store Connect / Play Console.

### Assets & Accounts Required Before Store Submission
1. Add brand icon assets in `mobile/assets/` and reference them in `mobile/app.json`:
   - `icon.png` (`1024×1024` RGB PNG, no transparency for iOS)
   - `adaptive-icon.png` (`1024×1024` foreground PNG on `#000000` background for Android)
   - `splash.png` (high-res splash PNG on `#000000` background)
2. Replace placeholders in `mobile/eas.json`: `YOUR_APP_STORE_CONNECT_APP_ID`, `YOUR_APPLE_TEAM_ID`, and provide local `./google-play-key.json` (gitignored).
3. Prepare store screenshots (iPhone 6.7", Android Phone), feature graphic (`1024×500`), Play Data Safety form, and App Store Privacy Nutrition Label.
4. Run `eas build --platform android --profile production` and `eas build --platform ios --profile production` (requires Expo EAS login + Apple/Google developer accounts).
5. Test on physical iPhone & Android devices before submitting to TestFlight / Play Internal Testing.

## 3. Known Issues & Remaining Gates
1. **Live Render Provisioning (Phase 6B):** Requires Render Dashboard login to create `optiva-technologies` + `optiva-postgres`, configure secrets, and add Render outbound IPs to Atlas Network Access.
2. **Data Migration Decision (Phase 7):** Local `db.sqlite3` backed up safely; awaiting approval to transfer existing rows vs seed fresh PostgreSQL catalog.
3. **Mobile Store Assets (Phase 9–10):** `mobile/assets/` PNG icons/splash not yet added.
4. **External Keys:** `GEMINI_API_KEY` / `OPENAI_API_KEY`, `RAZORPAY_*`, SMTP, and Cloudinary/S3 keys are unset locally (fallback/demo modes active).
5. **Windows Dev DNS (`9.9.9.100`):** Local PC primary DNS times out ~2s per SRV/TXT lookup before falling back to `192.168.0.1` (does not affect Render Linux servers).
6. **Optional Future Enhancements:** MongoDB Insights panel in Admin Analytics Dashboard; server-side Sentry monitoring; automated CI workflow on GitHub Actions.
