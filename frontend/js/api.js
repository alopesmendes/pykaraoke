// The only fetch wrapper in the frontend. Pages call api(), never fetch().
//
// - JSON in and out, Bearer token from session.js.
// - One silent refresh on 401, then one retry. Parallel 401s share one refresh call.
//   The refresh token rotates, so the new pair replaces the old one.
// - When the refresh fails, the session is cleared and the user goes to sign-in.html.

import { API_BASE, PREVIEW } from './config.js';
import { getTokens, setTokens, clearSession } from './session.js';

const KIND_BY_STATUS = {
  400: 'validation',
  401: 'unauthorized',
  403: 'forbidden',
  404: 'notFound',
  409: 'conflict',
};

export class ApiError extends Error {
  constructor(status, kind, body) {
    super(body?.detail ?? `HTTP ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.kind = kind;
    this.body = body ?? null;
    this.detail = body?.detail ?? null;
    this.code = body?.code ?? null;
  }
}

// Default: move to sign-in with a reason the page can translate. Tests replace it.
let signInRedirect = (reason) => {
  if (typeof location !== 'undefined') {
    location.replace(`sign-in.html?reason=${encodeURIComponent(reason)}`);
  }
};

export function setSignInRedirect(fn) {
  signInRedirect = fn;
}

async function send(path, { method, body, auth }) {
  if (PREVIEW) return (await import('./dev/preview.js')).previewResponse(path, method);
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (auth) {
    const tokens = getTokens();
    if (tokens?.access) headers.Authorization = `Bearer ${tokens.access}`;
  }
  try {
    return await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, 'network', null);
  }
}

async function readBody(res) {
  if (res.status === 204) return null;
  try {
    return await res.json();
  } catch {
    return null;
  }
}

async function unwrap(res) {
  if (res.ok) return readBody(res);
  const body = await readBody(res);
  throw new ApiError(res.status, KIND_BY_STATUS[res.status] ?? 'server', body);
}

let refreshing = null;

// Exchanges the refresh token for a new pair. Concurrent callers share one request.
function refreshTokens() {
  if (!refreshing) {
    refreshing = (async () => {
      const tokens = getTokens();
      if (!tokens?.refresh) throw new Error('no refresh token');
      const res = await send('/api/token/refresh/', {
        method: 'POST',
        body: { refresh: tokens.refresh },
        auth: false,
      });
      if (!res.ok) throw new Error('refresh refused');
      const data = await res.json();
      setTokens({ access: data.access, refresh: data.refresh });
    })().finally(() => {
      refreshing = null;
    });
  }
  return refreshing;
}

function endSession() {
  clearSession();
  signInRedirect('session-expired');
}

// Calls the API. `auth: false` for sign-up and sign-in, where a 401 is a wrong password.
export async function api(path, { method = 'GET', body, auth = true } = {}) {
  let res = await send(path, { method, body, auth });
  if (res.status === 401 && auth) {
    try {
      await refreshTokens();
    } catch {
      endSession();
      throw new ApiError(401, 'unauthorized', null);
    }
    res = await send(path, { method, body, auth });
    if (res.status === 401) {
      endSession();
      throw new ApiError(401, 'unauthorized', await readBody(res));
    }
  }
  return unwrap(res);
}
