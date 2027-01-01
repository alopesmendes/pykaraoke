// The only fetch wrapper in the frontend. Pages call api(), never fetch().
//
// - JSON in and out, Bearer token from session.js.
// - One silent refresh on 401, then one retry. Parallel 401s share one refresh call.
//   The refresh token rotates, so the new pair replaces the old one.
// - When the refresh is refused (400 or 401), the session is cleared and the user goes to sign-in.html.
//   When the refresh cannot be reached (network, 5xx), the session is kept: an outage is not a sign-out.
// - Every request has a timeout. A GET that fails for a transport reason or a 502/503/504 is retried silently;
//   a write is never retried, because a lost answer could mean the write happened.
// - A request still open after WAKING_NOTICE_MS tells the listener (setSlowRequestListener), so a page can show
//   "the server is waking up" while it waits.

import {
  API_BASE,
  PREVIEW,
  REQUEST_TIMEOUT_MS,
  WAKING_NOTICE_MS,
  RETRY_DELAYS_MS,
} from './config.js';
import { getTokens, setTokens, clearSession } from './session.js';

const KIND_BY_STATUS = {
  400: 'validation',
  401: 'unauthorized',
  403: 'forbidden',
  404: 'notFound',
  409: 'conflict',
};

// The server is up but cannot answer now (a deploy, a proxy, a database outage behind the proxy).
const UNAVAILABLE_STATUS = [502, 503, 504];

export class ApiError extends Error {
  constructor(status, kind, body) {
    super(body?.detail ?? `HTTP ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.kind = kind;
    this.body = body ?? null;
    this.detail = body?.detail ?? null;
    this.code = body?.code ?? null;
    // Set on a network failure only: true when the browser itself reports no connection.
    this.offline = false;
  }
}

// The refresh was refused: the tokens are no good, so the session ends.
class RefreshRefused extends Error {}

function classify(status) {
  if (UNAVAILABLE_STATUS.includes(status)) return 'unavailable';
  return KIND_BY_STATUS[status] ?? 'server';
}

// Timing can be changed by tests only (setTimings). Pages never call it.
const timing = {
  timeoutMs: REQUEST_TIMEOUT_MS,
  slowMs: WAKING_NOTICE_MS,
  retryDelaysMs: RETRY_DELAYS_MS,
};

export function setTimings(overrides) {
  Object.assign(timing, overrides);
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

// Told true when a request has been open for WAKING_NOTICE_MS, and false when none is left.
let slowListener = () => {};
let slowRequests = 0;

export function setSlowRequestListener(fn) {
  slowListener = fn;
}

function markSlow(delta) {
  slowRequests += delta;
  slowListener(slowRequests > 0);
}

function networkError() {
  const err = new ApiError(0, 'network', null);
  err.offline = globalThis.navigator?.onLine === false;
  return err;
}

async function send(path, { method, body, auth }) {
  if (PREVIEW) return (await import('./dev/preview.js')).previewResponse(path, method);
  const headers = { Accept: 'application/json' };
  // A FormData body (the guest CSV upload) keeps the browser's own multipart type.
  const isForm = typeof FormData !== 'undefined' && body instanceof FormData;
  if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json';
  if (auth) {
    const tokens = getTokens();
    if (tokens?.access) headers.Authorization = `Bearer ${tokens.access}`;
  }
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timing.timeoutMs);
  let slow = false;
  const slowTimer = setTimeout(() => {
    slow = true;
    markSlow(1);
  }, timing.slowMs);
  try {
    return await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch {
    throw networkError();
  } finally {
    clearTimeout(timeout);
    clearTimeout(slowTimer);
    if (slow) markSlow(-1);
  }
}

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Sends the request, and for a GET retries a transport failure or a 502/503/504 with the configured delays.
// After the last retry, a failure is thrown and an unavailable answer is returned for unwrap() to classify.
async function sendWithRetry(path, { method, body, auth, retry = true }) {
  const delays = method === 'GET' && retry ? timing.retryDelaysMs : [];
  for (let attempt = 0; ; attempt += 1) {
    let res = null;
    let failure = null;
    try {
      res = await send(path, { method, body, auth });
    } catch (err) {
      failure = err;
    }
    const retryable = failure !== null || UNAVAILABLE_STATUS.includes(res.status);
    if (!retryable || attempt >= delays.length) {
      if (failure) throw failure;
      return res;
    }
    await delay(delays[attempt]);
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
  throw new ApiError(res.status, classify(res.status), body);
}

let refreshing = null;

// Exchanges the refresh token for a new pair. Concurrent callers share one request.
function refreshTokens() {
  if (!refreshing) {
    refreshing = (async () => {
      const tokens = getTokens();
      if (!tokens?.refresh) throw new RefreshRefused();
      const res = await send('/api/token/refresh/', {
        method: 'POST',
        body: { refresh: tokens.refresh },
        auth: false,
      });
      if (res.status === 400 || res.status === 401) throw new RefreshRefused();
      if (!res.ok) throw new ApiError(res.status, classify(res.status), null);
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
// `retry: false` for a request that must be sent once (the health check polls on its own schedule).
export async function api(path, { method = 'GET', body, auth = true, retry = true } = {}) {
  let res = await sendWithRetry(path, { method, body, auth, retry });
  if (res.status === 401 && auth) {
    try {
      await refreshTokens();
    } catch (err) {
      if (err instanceof RefreshRefused) {
        endSession();
        throw new ApiError(401, 'unauthorized', null);
      }
      // The refresh could not be reached: keep the session and report the outage.
      throw err;
    }
    res = await sendWithRetry(path, { method, body, auth, retry });
    if (res.status === 401) {
      endSession();
      throw new ApiError(401, 'unauthorized', await readBody(res));
    }
  }
  return unwrap(res);
}
