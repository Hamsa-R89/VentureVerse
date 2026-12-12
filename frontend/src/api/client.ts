import type { TokenResponse } from '../types/api';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) || '/api/v1';

const ACCESS_TOKEN_KEY = 'vv_access_token';
const REFRESH_TOKEN_KEY = 'vv_refresh_token';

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
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setAuthTokens(tokens: TokenResponse): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
  localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
}

export function clearAuthTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

type SessionExpiredListener = () => void;
let onSessionExpired: SessionExpiredListener | null = null;

export function registerSessionExpiredListener(listener: SessionExpiredListener | null): void {
  onSessionExpired = listener;
}

let activeRefreshPromise: Promise<boolean> | null = null;

async function attemptTokenRefresh(): Promise<boolean> {
  if (activeRefreshPromise) return activeRefreshPromise;

  const refreshToken = getRefreshToken();
  if (!refreshToken) return false;

  activeRefreshPromise = (async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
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

function extractErrorPayload(data: unknown, fallback: string): { message: string; code: string } {
  if (data && typeof data === 'object') {
    const obj = data as Record<string, unknown>;
    if (obj.error && typeof obj.error === 'object') {
      const errObj = obj.error as Record<string, unknown>;
      return {
        message: typeof errObj.message === 'string' ? errObj.message : fallback,
        code: typeof errObj.code === 'string' ? errObj.code : 'api_error',
      };
    }
    if (typeof obj.detail === 'string') {
      return { message: obj.detail, code: 'validation_error' };
    }
    if (Array.isArray(obj.detail) && obj.detail.length > 0) {
      const first = obj.detail[0] as Record<string, unknown>;
      const loc = Array.isArray(first.loc) ? first.loc.join('.') : '';
      const msg = typeof first.msg === 'string' ? first.msg : fallback;
      return { message: loc ? `${loc}: ${msg}` : msg, code: 'validation_error' };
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
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, headers = {}, skipAuth = false, skipRefresh = false } = options;

  const buildHeaders = (): Record<string, string> => {
    const h: Record<string, string> = { ...headers };
    if (body !== undefined) {
      h['Content-Type'] = 'application/json';
    }
    if (!skipAuth) {
      const token = getAccessToken();
      if (token) {
        h.Authorization = `Bearer ${token}`;
      }
    }
    return h;
  };

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: buildHeaders(),
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(
      'Unable to reach the VentureVerse backend server. Verify the API is running.',
      0,
      'network_error',
    );
  }

  if (response.status === 401 && !skipAuth && !skipRefresh) {
    const refreshed = await attemptTokenRefresh();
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
