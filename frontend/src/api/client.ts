import type { ApiResponse, TokenBundle } from './types';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';
const API_PREFIX = `${API_BASE}/api/v1`;

const ACCESS_KEY = 'fc_access_token';
const REFRESH_KEY = 'fc_refresh_token';

export const tokenStore = {
  getAccess: () => localStorage.getItem(ACCESS_KEY),
  getRefresh: () => localStorage.getItem(REFRESH_KEY),
  set: (access: string, refresh: string) => {
    localStorage.setItem(ACCESS_KEY, access);
    localStorage.setItem(REFRESH_KEY, refresh);
  },
  clear: () => {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

export class ApiError extends Error {
  code: string;
  status: number;
  constructor(code: string, message: string, status: number) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  auth?: boolean;
  retry?: boolean;
}

async function refreshTokens(): Promise<boolean> {
  const refresh = tokenStore.getRefresh();
  if (!refresh) return false;
  try {
    const resp = await fetch(`${API_PREFIX}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!resp.ok) return false;
    const payload = (await resp.json()) as ApiResponse<{ access_token: string; refresh_token: string }>;
    tokenStore.set(payload.data.access_token, payload.data.refresh_token);
    return true;
  } catch {
    return false;
  }
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, auth = true, retry = true } = options;
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };

  if (auth) {
    const token = tokenStore.getAccess();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  const resp = await fetch(`${API_PREFIX}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (resp.status === 401 && auth && retry) {
    const refreshed = await refreshTokens();
    if (refreshed) {
      return apiRequest<T>(path, { ...options, retry: false });
    }
    tokenStore.clear();
  }

  let payload: ApiResponse<T> | null = null;
  try {
    payload = (await resp.json()) as ApiResponse<T>;
  } catch {
    payload = null;
  }

  if (!resp.ok) {
    const code = payload?.code ?? 'INTERNAL_ERROR';
    const message = payload?.message ?? `Request failed (${resp.status})`;
    throw new ApiError(code, message, resp.status);
  }

  return (payload as ApiResponse<T>).data;
}

export async function loginWithPassword(username: string, password: string): Promise<TokenBundle> {
  const data = await apiRequest<TokenBundle>('/auth/login', {
    method: 'POST',
    auth: false,
    body: { username, password },
  });
  tokenStore.set(data.access_token, data.refresh_token);
  return data;
}

export interface RegisterResult {
  email: string;
  email_verified: boolean;
  dev_code?: string;
}

export async function registerAccount(
  username: string,
  email: string,
  password: string,
): Promise<RegisterResult> {
  return apiRequest<RegisterResult>('/auth/register', {
    method: 'POST',
    auth: false,
    body: { username, email, password },
  });
}

export async function verifyEmail(email: string, code: string): Promise<void> {
  await apiRequest('/auth/verify-email', { method: 'POST', auth: false, body: { email, code } });
}

export async function resendCode(email: string): Promise<{ dev_code?: string }> {
  return apiRequest<{ dev_code?: string }>('/auth/resend-code', {
    method: 'POST',
    auth: false,
    body: { email },
  });
}

export async function forgotPassword(email: string): Promise<{ dev_code?: string }> {
  return apiRequest<{ dev_code?: string }>('/auth/forgot-password', {
    method: 'POST',
    auth: false,
    body: { email },
  });
}

export async function resetPassword(email: string, code: string, newPassword: string): Promise<void> {
  await apiRequest('/auth/reset-password', {
    method: 'POST',
    auth: false,
    body: { email, code, new_password: newPassword },
  });
}

export async function logout(): Promise<void> {
  const refresh = tokenStore.getRefresh();
  try {
    await apiRequest('/auth/logout', { method: 'POST', body: { refresh_token: refresh } });
  } catch {
    // ignore network errors on logout
  }
  tokenStore.clear();
}
