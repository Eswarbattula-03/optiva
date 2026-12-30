# OPTIVA — Vercel Edge Proxy Deployment Guide

## Architecture Decision
This repository contains:
- **`backend/`** — Full-stack **Django 5.2** server-rendered web application (11 template apps, WhiteNoise static files, HTTP 206 brand film streaming, Three.js + GSAP 3D viewer, DRF REST APIs, PostgreSQL primary DB, MongoDB Atlas secondary event DB).
- **`mobile/`** — Native **React Native + Expo SDK 58** iOS/Android app (not a Next.js web app).
- There is **no separate React/Next.js web frontend**.

Because Django templates cannot be built as a static SPA, **`vercel.json`** configures Vercel as a **zero-rewrite Edge Reverse Proxy** in front of the live Render backend (`https://optiva-1-qupo.onrender.com`):
- **Browser ↔ Vercel Edge (`https://<your-app>.vercel.app`) ↔ Render Django (`https://optiva-1-qupo.onrender.com`)**
- Preserves **all** 24+ Django pages, authentication cookies (`SameSite=Lax`, same-origin!), CSRF protection, Cart, Checkout, Razorpay webhooks, AI Assistant, Media Studio, Admin Dashboard, brand film (`HTTP 206`), and Three.js 3D viewer.
- Exposes **no** repository files, `.env` values, or secrets (`outputDirectory: "vercel_public"` contains only `robots.txt`).
- **Important:** `trailingSlash` is intentionally omitted so Django's trailing-slash URLs (`/products/`, `/accounts/login/`, `/api/...`) never enter redirect loops.

---

## Step-by-Step Vercel Import
1. Open [Vercel Dashboard](https://vercel.com/new) and sign in with GitHub.
2. Click **Import** on **`Eswarbattula-03/optiva`** (branch: **`main`**).
3. Configure these **exact** settings:
   - **Root Directory:** `./` *(keep repository root — do NOT set to `backend` or `mobile`)*
   - **Framework Preset:** `Other`
   - **Build Command:** *(leave empty)*
   - **Output Directory:** `vercel_public` *(auto-detected from `vercel.json`)*
   - **Environment Variables:** None required on Vercel (all secrets stay securely on Render!).
4. Click **Deploy**.
5. Once Vercel assigns your URL (e.g. `https://optiva-web.vercel.app`), add it to **Render → Environment** so `POST` forms (Login, Register, Cart, Checkout, AI Chat, Newsletter) pass Django CSRF validation:
   - **`VERCEL_FRONTEND_URL`** = `https://<your-assigned-vercel-domain>.vercel.app`
   - *(Optional for preview URLs: `ALLOW_VERCEL_ORIGINS=True`)*
6. Click **Save** on Render (triggers quick reload) and test every route on `https://<your-assigned-vercel-domain>.vercel.app`.
