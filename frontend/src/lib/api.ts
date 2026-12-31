const API_BASE = '/api/v1';
const CART_SID_KEY = 'mpinges_cart_sid_header';

// The session token is transported by an HttpOnly, Secure, SameSite=Lax cookie
// set by the API on login and cleared on logout. It is deliberately NOT stored
// in localStorage: anything readable from JavaScript is readable by any
// injected script, and a stolen JWT is valid until it expires. `credentials:
// 'include'` below is what makes the cookie travel with each request.
export function getStoredToken(): string | null {
  return null;
}

export function setStoredToken(_token: string | null): void {
  // Kept as a no-op so callers that used to persist the token keep working.
  // Clearing local state is enough; the cookie is cleared by the server.
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function errorMessage(err: unknown, fallback = 'Something went wrong'): string {
  return err instanceof Error && err.message ? err.message : fallback;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  const sid = (() => {
    try {
      return localStorage.getItem(CART_SID_KEY);
    } catch {
      return null;
    }
  })();
  if (sid && !headers.has('X-Cart-Session')) {
    headers.set('X-Cart-Session', sid);
  }
  if (init.body && typeof init.body === 'string' && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: 'include',
  });

  const newSid = res.headers.get('X-Cart-Session');
  if (newSid) {
    try {
      localStorage.setItem(CART_SID_KEY, newSid);
    } catch {
      // ignore
    }
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (typeof err.detail === 'string') detail = err.detail;
      else if (Array.isArray(err.detail) && err.detail[0]?.msg) detail = err.detail[0].msg;
    } catch {
      // ignore
    }
    throw new ApiError(res.status, detail);
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  get: <T>(path: string) => apiFetch<T>(path),
  post: <T>(path: string, body?: unknown) =>
    apiFetch<T>(path, { method: 'POST', body: body !== undefined ? JSON.stringify(body) : undefined }),
  upload: <T>(path: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return apiFetch<T>(path, { method: 'POST', body: form });
  },
  patch: <T>(path: string, body?: unknown) =>
    apiFetch<T>(path, { method: 'PATCH', body: body !== undefined ? JSON.stringify(body) : undefined }),
  delete: <T>(path: string) => apiFetch<T>(path, { method: 'DELETE' }),
};
