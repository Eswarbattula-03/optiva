# OPTIVA Mobile — Native Android & iOS Application

Cross-platform **React Native (Expo SDK 52 + TypeScript)** native mobile app connected directly to your **Python Django REST API** (`/api/mobile/`).

## Screens & Features

- **Branded Splash Screen** (`SplashScreen.tsx`) — Animated monochrome OPTIVA identity reveal.
- **Secure Auth** (`AuthScreen.tsx`) — Token-based Login & Registration stored in `expo-secure-store` (iOS Keychain / Android Keystore).
- **Dashboard** (`DashboardScreen.tsx`) — Greeting, brand film cinema launcher, paired hardware telemetry, quick tiles, and featured lineup.
- **OPTIVA Vision Devices** (`DevicesScreen.tsx`) — Pair, connect/standby, unpair, battery & Wi-Fi 7 readouts.
- **3D Spatial Workspace** (`WorkspaceScreen.tsx`) — Environment presets (*Obsidian*, *Gallery*, *Horizon*), add/edit/close floating notes synced to Django.
- **Virtual Cinema** (`CinemaScreen.tsx`) — Native `expo-av` playback streaming your uploaded `optiva_brand_film.mp4` and product films.
- **Store & Checkout** (`StoreScreen.tsx`) — Search, product catalog, cart drawer, and atomic COD checkout via Django API.
- **AI Personal Assistant** (`AssistantScreen.tsx`) — Live chat connected to `/api/mobile/assistant/chat/`.
- **Cloud Vault** (`CloudScreen.tsx`) — Native document picker uploads directly to Django `media/cloud_vault/`.
- **Profile & Settings** (`ProfileScreen.tsx`) — Dark/Light mode toggle, notification permissions (`expo-notifications`), spatial audio prefs, order history, and Sign Out.

## Run Locally (Windows CMD)

```cmd
cd "c:\opevaa - project\optiva_mobile"
npm install
copy .env.example .env
```

Start your Django server bound to your LAN interface so physical phones can reach it:
```cmd
cd "c:\opevaa - project\optiva"
python manage.py runserver 0.0.0.0:8000
```

Then start Expo:
```cmd
cd "c:\opevaa - project\optiva_mobile"
npx expo start
```
- **Android Emulator:** Uses `http://10.0.2.2:8000` automatically.
- **Physical Phone (Expo Go):** Set `EXPO_PUBLIC_API_URL=http://<YOUR_PC_IP>:8000` in `.env` and add your PC IP to `ALLOWED_HOSTS` in Django `.env`.

## Build Android APK / Google Play AAB & iOS App Store IPA

```cmd
npm install -g eas-cli
eas login
eas build:configure

# Android preview APK (direct install / testing)
eas build --platform android --profile preview

# Android production AAB (Google Play Store)
eas build --platform android --profile production

# iOS production IPA (Apple App Store — macOS not required with EAS Cloud)
eas build --platform ios --profile production

# Submit to stores
eas submit --platform android --profile production
eas submit --platform ios --profile production
```

Update `expo.ios.bundleIdentifier`, `expo.android.package`, and `eas.json` (`EXPO_PUBLIC_API_URL`, `ascAppId`, `appleTeamId`, `google-play-key.json`) with your real store credentials before submitting.

## Demo Login
- **Username:** `aarav`
- **Password:** `OptivaUser@2026`
