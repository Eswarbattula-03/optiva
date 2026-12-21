import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

const TOKEN_KEY = "optiva_auth_token";
const URL_KEY = "optiva_api_base_url";
const DEFAULT_TIMEOUT_MS = 15000;

function normalizeBaseUrl(raw: string): string {
  return raw.trim().replace(/\/+$/, "");
}

export const ENV_API_BASE_URL = process.env.EXPO_PUBLIC_API_URL
  ? normalizeBaseUrl(process.env.EXPO_PUBLIC_API_URL)
  : "";

export const DEFAULT_API_BASE_URL =
  ENV_API_BASE_URL ||
  (Platform.OS === "android" ? "http://10.0.2.2:8000" : "http://127.0.0.1:8000");

let cachedBaseUrl = DEFAULT_API_BASE_URL;

/**
 * Returns the active Django API base URL.
 * Always prefers EXPO_PUBLIC_API_URL from .env when set so updating a
 * Cloudflare Quick Tunnel URL in .env takes effect immediately on restart,
 * unless the user explicitly saved a newer manual override in the app.
 */
export async function getApiBaseUrl(): Promise<string> {
  if (ENV_API_BASE_URL) {
    try {
      const saved = await SecureStore.getItemAsync(URL_KEY);
      // Clear stale saved Quick Tunnel URLs automatically when .env changes
      if (saved && normalizeBaseUrl(saved) !== ENV_API_BASE_URL) {
        const isSavedQuickTunnel = saved.includes(".trycloudflare.com");
        if (isSavedQuickTunnel) {
          await SecureStore.deleteItemAsync(URL_KEY);
          cachedBaseUrl = ENV_API_BASE_URL;
          return cachedBaseUrl;
        }
        cachedBaseUrl = normalizeBaseUrl(saved);
        return cachedBaseUrl;
      }
    } catch {}
    cachedBaseUrl = ENV_API_BASE_URL;
    return cachedBaseUrl;
  }

  try {
    const saved = await SecureStore.getItemAsync(URL_KEY);
    if (saved) {
      cachedBaseUrl = normalizeBaseUrl(saved);
      return cachedBaseUrl;
    }
  } catch {}
  return cachedBaseUrl;
}

export async function setApiBaseUrl(url: string): Promise<string> {
  const clean = normalizeBaseUrl(url);
  if (!clean.startsWith("http://") && !clean.startsWith("https://")) {
    throw new Error("Server URL must start with https:// or http://");
  }
  cachedBaseUrl = clean;
  await SecureStore.setItemAsync(URL_KEY, clean);
  return clean;
}

export async function resetApiBaseUrl(): Promise<string> {
  try {
    await SecureStore.deleteItemAsync(URL_KEY);
  } catch {}
  cachedBaseUrl = DEFAULT_API_BASE_URL;
  return cachedBaseUrl;
}

export function resolveMediaUrl(url: string | null | undefined, activeBaseUrl?: string): string {
  if (!url) return "";
  const base = normalizeBaseUrl(activeBaseUrl || cachedBaseUrl || DEFAULT_API_BASE_URL);
  if (url.startsWith("/")) {
    return `${base}${url}`;
  }
  // Upgrade http:// trycloudflare media URLs to https:// for iOS ATS compliance
  if (url.startsWith("http://") && url.includes(".trycloudflare.com")) {
    return url.replace(/^http:\/\//i, "https://");
  }
  return url;
}

export async function getAuthToken(): Promise<string | null> {
  try {
    return await SecureStore.getItemAsync(TOKEN_KEY);
  } catch {
    return null;
  }
}

export async function setAuthToken(token: string | null): Promise<void> {
  if (token) {
    await SecureStore.setItemAsync(TOKEN_KEY, token);
  } else {
    await SecureStore.deleteItemAsync(TOKEN_KEY);
  }
}

export async function testBackendConnection(overrideUrl?: string): Promise<{
  ok: boolean;
  status: number;
  url: string;
  message: string;
}> {
  const baseUrl = normalizeBaseUrl(overrideUrl || (await getApiBaseUrl()));
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10000);
  try {
    const res = await fetch(`${baseUrl}/api/mobile/products/`, {
      method: "GET",
      headers: { Accept: "application/json" },
      signal: controller.signal,
    });
    clearTimeout(timer);
    if (res.ok) {
      return { ok: true, status: res.status, url: baseUrl, message: "Connected to OPTIVA backend." };
    }
    if (res.status === 400) {
      return { ok: false, status: 400, url: baseUrl, message: "HTTP 400: Django ALLOWED_HOSTS rejected this tunnel hostname." };
    }
    if (res.status === 502) {
      return { ok: false, status: 502, url: baseUrl, message: "HTTP 502: Cloudflare Tunnel is reachable, but Django is not running on 127.0.0.1:8000." };
    }
    return { ok: false, status: res.status, url: baseUrl, message: `Server returned HTTP ${res.status}.` };
  } catch (err: any) {
    clearTimeout(timer);
    if (err?.name === "AbortError") {
      return { ok: false, status: 0, url: baseUrl, message: "Request timed out. Verify your tunnel URL and internet connection." };
    }
    return { ok: false, status: 0, url: baseUrl, message: `Cannot reach ${baseUrl}. Make sure Cloudflare Tunnel is running and the URL is current.` };
  }
}

export async function apiRequest<T = any>(
  path: string,
  options: RequestInit = {},
  timeoutMs: number = DEFAULT_TIMEOUT_MS
): Promise<T> {
  const baseUrl = await getApiBaseUrl();
  const token = await getAuthToken();
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Token ${token}`;
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  let response: Response;
  try {
    response = await fetch(`${baseUrl}${normalizedPath}`, {
      ...options,
      headers,
      signal: options.signal || controller.signal,
    });
  } catch (err: any) {
    clearTimeout(timer);
    if (err?.name === "AbortError") {
      throw new Error(`Request timed out after ${Math.round(timeoutMs / 1000)}s while connecting to ${baseUrl}.`);
    }
    throw new Error(
      `Network error: unable to reach ${baseUrl}. Check that Django and Cloudflare Tunnel are running and your iPhone has internet.`
    );
  }
  clearTimeout(timer);

  const text = await response.text();
  let json: any = {};
  try {
    json = text ? JSON.parse(text) : {};
  } catch {
    if (response.status === 400) {
      throw new Error("HTTP 400 (DisallowedHost): Add the active tunnel hostname to Django ALLOWED_HOSTS.");
    }
    if (response.status === 403) {
      throw new Error("HTTP 403 (Forbidden): Check Django CSRF_TRUSTED_ORIGINS or authentication token.");
    }
    if (response.status === 502) {
      throw new Error("HTTP 502 (Bad Gateway): Tunnel is up, but Django backend is offline on port 8000.");
    }
    throw new Error(`Server returned non-JSON response (HTTP ${response.status}).`);
  }

  if (!response.ok) {
    throw new Error(json.error || json.detail || `Request failed (HTTP ${response.status}).`);
  }
  return json as T;
}
