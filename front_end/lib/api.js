import { getAuth } from 'firebase/auth';
import { app } from './firebase';

export function getBaseUrl() {
  if (typeof window !== 'undefined') {
    const override = window.localStorage.getItem('apiBaseOverride');
    if (override) return override;
  }
  return process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';
}

export async function apiFetch(path, options = {}) {
  const auth = getAuth(app);
  const user = auth.currentUser;
  const attachAuth = typeof window === 'undefined' ? true : (window.localStorage.getItem('attachAuth') ?? 'true') !== 'false';
  const token = attachAuth && user ? await user.getIdToken() : null;
  const headers = new Headers(options.headers || {});
  if (token) headers.set('Authorization', `Bearer ${token}`);
  const url = `${getBaseUrl()}${path}`;
  const started = typeof performance !== 'undefined' ? performance.now() : Date.now();
  const res = await fetch(url, { ...options, headers });
  const ended = typeof performance !== 'undefined' ? performance.now() : Date.now();
  const durationMs = Math.round(ended - started);
  const meta = {
    url,
    status: res.status,
    durationMs,
    xCache: res.headers.get('x-cache') || null,
    rateLimitRemaining: res.headers.get('x-ratelimit-remaining') || null,
  };
  if (!res.ok) {
    const text = await res.text();
    const err = new Error(`API ${res.status}: ${text}`);
    err.meta = meta;
    throw err;
  }
  const ct = res.headers.get('content-type') || '';
  const data = ct.includes('application/json') ? await res.json() : await res.text();
  return { data, meta };
}
