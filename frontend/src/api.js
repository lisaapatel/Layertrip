/**
 * In dev, set VITE_API_BASE=http://127.0.0.1:8000 in frontend/.env.development
 * to call the API directly (avoids Vite proxy ETIMEDOUT on some setups).
 * Leave unset to use same-origin /api (Vite proxy).
 */
const raw = (import.meta.env.VITE_API_BASE || '').trim().replace(/\/$/, '')

export function apiUrl(path) {
  const p = path.startsWith('/') ? path : `/${path}`
  return raw ? `${raw}${p}` : p
}
