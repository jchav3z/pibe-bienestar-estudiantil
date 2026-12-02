const configuredApiUrl = (import.meta.env.VITE_API_URL || '').trim();
const API_URL = (configuredApiUrl || (import.meta.env.DEV ? '/api' : '')).replace(/\/+$/, '');
let csrfToken = '';

export class ApiError extends Error {
  constructor(message, statusCode = 0, data = null) {
    super(message);
    this.name = 'ApiError';
    this.statusCode = statusCode;
    this.data = data;
  }
}

function readableError(data, fallback) {
  if (!data) return fallback;
  if (typeof data.detail === 'string') return data.detail;
  const first = Object.values(data).flat(Infinity).find((value) => typeof value === 'string');
  return first || fallback;
}

async function ensureCsrf() {
  if (!API_URL) {
    throw new ApiError('La API no está configurada para este despliegue. Define VITE_API_URL para conectar los servicios.', 0);
  }
  const response = await fetch(`${API_URL}/auth/csrf/`, { credentials: 'include' });
  const data = await response.json().catch(() => ({}));
  if (!response.ok || !data.csrfToken) {
    throw new ApiError(readableError(data, 'No se pudo preparar una sesión segura. Intenta nuevamente.'), response.status);
  }
  csrfToken = data.csrfToken || csrfToken;
}

export async function api(path, options = {}) {
  if (!API_URL) {
    throw new ApiError('La API no está configurada para este despliegue. Define VITE_API_URL para conectar los servicios.', 0);
  }
  const method = (options.method || 'GET').toUpperCase();
  if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes(method)) await ensureCsrf();
  const headers = { Accept: 'application/json', ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...options.headers };
  if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes(method) && csrfToken) headers['X-CSRFToken'] = csrfToken;
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    method,
    headers,
    credentials: 'include',
    body: options.body && typeof options.body !== 'string' ? JSON.stringify(options.body) : options.body,
  });
  if (response.status === 204) return null;
  const contentType = response.headers.get('content-type') || '';
  const data = contentType.includes('application/json') ? await response.json() : await response.text();
  if (!response.ok) throw new ApiError(readableError(data, 'No se pudo completar la solicitud.'), response.status, data);
  return data;
}

export function apiUrl(path) {
  return API_URL ? `${API_URL}${path}` : '';
}
