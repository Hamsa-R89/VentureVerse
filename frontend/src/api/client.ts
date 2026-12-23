import type { TokenResponse } from '../types/api';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) || '/api/v1';
const CSRF_COOKIE_NAME = 'vv_csrf_token';
const CROSS_ORIGIN_REFRESH_KEY = 'vv_session_refresh';

/**
 * Security (Phase 11): Short-lived access tokens are held ONLY in memory (never localStorage).
 * On same-origin deployments (/api/v1), refresh tokens live strictly in HttpOnly cookies + CSRF.
 * On cross-origin deployments (e.g. separate static frontend + API domain where PSL blocks
 * cross-site SameSite=Lax cookies), the rotating refresh token is held in tab-scoped
 * sessionStorage so page refreshes preserve the session and logout revokes & clears it.
 */
let inMemoryAccessToken: string | null = null;

function isCrossOriginApi(): boolean {
  if (typeof window === 'undefined' || !/^https?:\/\//i.test(API_BASE_URL)) return false;
  try {
    return new URL(API_BASE_URL).origin !== window.location.origin;
  } catch {
    return false;
  }
}

export function getCrossOriginRefreshToken(): string | null {
  if (!isCrossOriginApi() || typeof sessionStorage === 'undefined') return null;
  try {
    return sessionStorage.getItem(CROSS_ORIGIN_REFRESH_KEY);
  } catch {
    return null;
  }
}

export class ApiError extends Error {
  status: number;
  code: string;
  retryAfter: number | null;
  details: unknown;

  constructor(message: string, status: number, code = 'api_error', retryAfter: number | null = null, details?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.retryAfter = retryAfter;
    this.details = details;
  }
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function setAuthTokens(tokens: Pick<TokenResponse, 'access_token'> & Partial<Pick<TokenResponse, 'refresh_token'>>): void {
  inMemoryAccessToken = tokens.access_token;
  if (isCrossOriginApi() && tokens.refresh_token && typeof sessionStorage !== 'undefined') {
    try {
      sessionStorage.setItem(CROSS_ORIGIN_REFRESH_KEY, tokens.refresh_token);
    } catch {
      // Ignore storage quota/privacy restrictions
    }
  }
}

export function clearAuthTokens(): void {
  inMemoryAccessToken = null;
  if (typeof sessionStorage !== 'undefined') {
    try {
      sessionStorage.removeItem(CROSS_ORIGIN_REFRESH_KEY);
    } catch {
      // Ignore storage access restrictions
    }
  }
}

export function hasStoredRefreshSession(): boolean {
  return Boolean(getCsrfTokenFromCookie() || getCrossOriginRefreshToken());
}

export function getCsrfTokenFromCookie(): string | null {
  if (typeof document === 'undefined' || !document.cookie) return null;
  const parts = document.cookie.split(';');
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(`${CSRF_COOKIE_NAME}=`)) {
      return decodeURIComponent(trimmed.slice(CSRF_COOKIE_NAME.length + 1));
    }
  }
  return null;
}

type SessionExpiredListener = () => void;
let onSessionExpired: SessionExpiredListener | null = null;

export function registerSessionExpiredListener(listener: SessionExpiredListener | null): void {
  onSessionExpired = listener;
}

let activeRefreshPromise: Promise<boolean> | null = null;

const DEFAULT_REQUEST_TIMEOUT_MS = 30_000;
const AI_REQUEST_TIMEOUT_MS = 55_000;
const REFRESH_REQUEST_TIMEOUT_MS = 12_000;

function isAiRoute(path: string): boolean {
  return /\/(mentor|advisors|agents|evaluate|scenarios|connect-the-dots|ai\/)/i.test(path);
}

async function fetchWithTimeout(input: string, init: RequestInit, timeoutMs: number): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(input, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

export async function attemptCookieTokenRefresh(): Promise<boolean> {
  if (activeRefreshPromise) return activeRefreshPromise;

  activeRefreshPromise = (async () => {
    try {
      const headers: Record<string, string> = {};
      const crossOriginRefresh = getCrossOriginRefreshToken();
      let body: string | undefined;
      if (crossOriginRefresh) {
        headers['Content-Type'] = 'application/json';
        body = JSON.stringify({ refresh_token: crossOriginRefresh });
      } else {
        const csrf = getCsrfTokenFromCookie();
        if (csrf) {
          headers['X-CSRF-Token'] = csrf;
        }
      }
      const response = await fetchWithTimeout(
        `${API_BASE_URL}/auth/refresh`,
        {
          method: 'POST',
          credentials: 'include',
          headers,
          body,
        },
        REFRESH_REQUEST_TIMEOUT_MS,
      );
      if (!response.ok) {
        clearAuthTokens();
        return false;
      }
      const tokens = (await response.json()) as TokenResponse;
      setAuthTokens(tokens);
      return true;
    } catch {
      return false;
    } finally {
      activeRefreshPromise = null;
    }
  })();

  return activeRefreshPromise;
}

function formatValidationDetails(details: unknown): string | null {
  if (!Array.isArray(details) || details.length === 0) return null;
  const formatted: string[] = [];
  for (const item of details.slice(0, 3)) {
    if (!item || typeof item !== 'object') continue;
    const entry = item as Record<string, unknown>;
    const rawMsg = typeof entry.msg === 'string' ? entry.msg.replace(/^Value error,\s*/i, '').trim() : '';
    if (!rawMsg) continue;
    const locParts = Array.isArray(entry.loc)
      ? entry.loc.filter((part) => part !== 'body' && part !== 'query' && part !== 'path').map(String)
      : [];
    formatted.push(locParts.length > 0 ? `${locParts.join('.')}: ${rawMsg}` : rawMsg);
  }
  return formatted.length > 0 ? formatted.join(' ') : null;
}

function extractErrorPayload(data: unknown, fallback: string): { message: string; code: string } {
  if (data && typeof data === 'object') {
    const obj = data as Record<string, unknown>;
    if (obj.error && typeof obj.error === 'object') {
      const errObj = obj.error as Record<string, unknown>;
      const code = typeof errObj.code === 'string' ? errObj.code : 'api_error';
      const detailMessage = code === 'validation_error' ? formatValidationDetails(errObj.details) : null;
      return {
        message: detailMessage || (typeof errObj.message === 'string' ? errObj.message : fallback),
        code,
      };
    }
    if (typeof obj.detail === 'string') {
      return { message: obj.detail, code: 'validation_error' };
    }
    const detailMessage = formatValidationDetails(obj.detail);
    if (detailMessage) {
      return { message: detailMessage, code: 'validation_error' };
    }
  }
  return { message: fallback, code: 'api_error' };
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';
  body?: unknown;
  headers?: Record<string, string>;
  skipAuth?: boolean;
  skipRefresh?: boolean;
  timeoutMs?: number;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const {
    method = 'GET',
    body,
    headers = {},
    skipAuth = false,
    skipRefresh = false,
    timeoutMs,
  } = options;
  const effectiveTimeoutMs = timeoutMs ?? (isAiRoute(path) ? AI_REQUEST_TIMEOUT_MS : DEFAULT_REQUEST_TIMEOUT_MS);

  const buildHeaders = (): Record<string, string> => {
    const h: Record<string, string> = { ...headers };
    if (body !== undefined) {
      h['Content-Type'] = 'application/json';
    }
    if (!skipAuth && inMemoryAccessToken) {
      h.Authorization = `Bearer ${inMemoryAccessToken}`;
    }
    if (method !== 'GET') {
      const csrf = getCsrfTokenFromCookie();
      if (csrf && !h['X-CSRF-Token']) {
        h['X-CSRF-Token'] = csrf;
      }
    }
    return h;
  };

  let response: Response;
  try {
    response = await fetchWithTimeout(
      `${API_BASE_URL}${path}`,
      {
        method,
        credentials: 'include',
        headers: buildHeaders(),
        body: body !== undefined ? JSON.stringify(body) : undefined,
      },
      effectiveTimeoutMs,
    );
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError(
        'The request timed out while waiting for the server. Please try again.',
        408,
        'request_timeout',
      );
    }
    throw new ApiError(
      'Unable to reach the VentureVerse backend server. Verify the API is running.',
      0,
      'network_error',
    );
  }

  if (response.status === 401 && !skipAuth && !skipRefresh) {
    const refreshed = await attemptCookieTokenRefresh();
    if (refreshed) {
      return apiRequest<T>(path, { ...options, skipRefresh: true });
    }
    clearAuthTokens();
    onSessionExpired?.();
  }

  const contentType = response.headers.get('content-type') || '';
  const payload: unknown = contentType.includes('application/json')
    ? await response.json().catch(() => null)
    : await response.text().catch(() => null);

  if (!response.ok) {
    const retryHeader = response.headers.get('retry-after');
    const retryAfter = retryHeader ? Number.parseInt(retryHeader, 10) : null;
    const { message, code } = extractErrorPayload(payload, `Request failed with status ${response.status}`);
    throw new ApiError(
      message,
      response.status,
      code,
      Number.isFinite(retryAfter) ? retryAfter : null,
      payload,
    );
  }

  return payload as T;
}
