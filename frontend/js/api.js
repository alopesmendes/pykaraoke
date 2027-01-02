// The only fetch wrapper in the frontend. Pages call api(), never fetch().
//
// - JSON in and out, Bearer token from session.js.
// - One silent refresh on 401, then one retry. Parallel 401s share one refresh call.
//   The refresh token rotates, so the new pair replaces the old one.
// - When the refresh is refused (400 or 401), the session is cleared and the user goes to sign-in.html.
//   When the refresh cannot be reached (network, 5xx), the session is kept: an outage is not a sign-out.
// - Every request has a timeout. A GET that fails for a transport reason or a 502/503/504 is retried silently;
//   a write is never retried, because a lost answer could mean the write happened.
// - When the API has not answered for AWAKE_FOR_MS it may be asleep: one request goes first and wakes it, and every
//   other one waits for its answer. Parallel calls to a waking Render service are refused with a 429.
//   Only a request that can be sent again goes first: a GET, or a sign-in. Before any other write, a read does.
// - Never /health/: content blockers refuse it, and then nothing else was sent (#100).
// - The reads a participant's pages need are saved on the way (data-cache.js).
// - A request still open after WAKING_NOTICE_MS tells the listener (setSlowRequestListener), so a page can show
//   "the server is waking up" while it waits.

import {
  API_BASE,
  PREVIEW,
  REQUEST_TIMEOUT_MS,
  WAKING_NOTICE_MS,
  RETRY_DELAYS_MS,
  POLL_MS,
  POLL_EVERY_MS,
  AWAKE_FOR_MS,
  WAKE_GIVE_UP_MS,
} from './config.js';
import { getTokens, setTokens, clearSession, sessionId } from './session.js';
import { saveAnswer, eraseSaved, eraseAfterWrite } from './data-cache.js';

const WHO_AM_I = '/api/me/';
const LAST_ANSWER_KEY = 'pykaraoke.lastAnswer';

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

// The person signed out, or someone else signed in, while a request was on its way.
class SessionReplaced extends ApiError {
  constructor() {
    super(401, 'unauthorized', null);
    this.gaveUp = true; // not worth a retry
  }
}

const currentSession = () => ({ id: sessionId(), open: getTokens() !== null });

// A request belongs to the session that asked for it, and must never go on with the tokens of another one.
// The tokens are checked too, because a session from before the ids existed has none.
function checkSession(asked) {
  if (sessionId() !== asked.id || (asked.open && !getTokens())) throw new SessionReplaced();
}

// Render answers 429 by itself while a service wakes. The API's own 429 always carries a code.
function isUnavailable(status, body) {
  return UNAVAILABLE_STATUS.includes(status) || (status === 429 && !body?.code);
}

function classify(status, body) {
  if (isUnavailable(status, body)) return 'unavailable';
  return KIND_BY_STATUS[status] ?? 'server';
}

// Timing can be changed by tests only (setTimings). Pages never call it.
const timing = {
  timeoutMs: REQUEST_TIMEOUT_MS,
  slowMs: WAKING_NOTICE_MS,
  retryDelaysMs: RETRY_DELAYS_MS,
  wakePollMs: POLL_MS,
  wakePollEveryMs: POLL_EVERY_MS,
  wakeGiveUpMs: WAKE_GIVE_UP_MS,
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

// Default: open the page again for the session that is there now, or go to sign-in when there is none (boot() decides).
// Tests replace it.
let sessionChangeListener = () => {
  if (typeof location !== 'undefined') location.reload();
};

export function setSessionChangeListener(fn) {
  sessionChangeListener = fn;
}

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

const isOffline = () => globalThis.navigator?.onLine === false;

function networkError() {
  const err = new ApiError(0, 'network', null);
  err.offline = isOffline();
  return err;
}

// Runs the work, and tells the listener when it takes longer than the slow limit.
async function noticeWhenSlow(work) {
  let slow = false;
  const timer = setTimeout(() => {
    slow = true;
    markSlow(1);
  }, timing.slowMs);
  try {
    return await work();
  } finally {
    clearTimeout(timer);
    if (slow) markSlow(-1);
  }
}

// A fetch with a time limit, which covers the body too. No complete answer, for any reason, is a network error.
async function fetchWithin(timeoutMs, path, init) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${API_BASE}${path}`, { ...init, signal: controller.signal });
    await readBody(res);
    return res;
  } catch {
    throw networkError();
  } finally {
    clearTimeout(timeout);
  }
}

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// ---- The wake gate ----

function answeredRecently() {
  const age = Date.now() - Number(localStorage.getItem(LAST_ANSWER_KEY) ?? NaN);
  return age >= 0 && age < AWAKE_FOR_MS;
}

function noteAnswer(up) {
  try {
    if (up) localStorage.setItem(LAST_ANSWER_KEY, String(Date.now()));
    else localStorage.removeItem(LAST_ANSWER_KEY);
  } catch {
    // Storage is full: the next request goes first again.
  }
}

let waking = null;

// Runs `attempt` as the one request that wakes the server. The others wait on `waking`.
function goFirst(attempt) {
  waking = noticeWhenSlow(() => untilAnswered(attempt)).finally(() => {
    waking = null;
  });
  return waking;
}

// Resolves when the API is awake: at once after a recent answer, otherwise when the request that goes first is
// answered. That is a read when no other request is on its way: without a token, its 401 is an answer like any other.
// Rejects with the last failure when it gives up, and that failure is not worth a retry.
export async function wakeServer() {
  if (PREVIEW || answeredRecently()) return;
  const headers = { Accept: 'application/json' };
  await (waking ?? goFirst((timeoutMs) => fetchWithin(timeoutMs, WHO_AM_I, { headers })));
}

// Sends again until the API itself answers, and returns that answer.
async function untilAnswered(attempt) {
  const giveUpAt = Date.now() + timing.wakeGiveUpMs;
  for (let tries = 0; ; tries += 1) {
    let failure;
    try {
      if (isOffline()) throw networkError();
      const res = await attempt(Math.min(timing.timeoutMs, giveUpAt - Date.now()));
      const body = await readBody(res);
      const hostPage = res.ok && res.status !== 204 && body === null; // not JSON: the host's own page
      if (!hostPage && !isUnavailable(res.status, body)) {
        noteAnswer(true);
        return res;
      }
      failure = new ApiError(res.status, 'unavailable', body);
    } catch (err) {
      failure = err;
    }
    const wait = timing.wakePollMs[tries] ?? timing.wakePollEveryMs;
    if (failure.gaveUp || failure.offline || Date.now() + wait >= giveUpAt) {
      failure.gaveUp = true;
      throw failure;
    }
    await delay(wait);
  }
}

// ---- Requests ----

async function send(path, request) {
  if (PREVIEW) return (await import('./dev/preview.js')).previewResponse(path, request.method);
  const attempt = (timeoutMs) => sendOnce(timeoutMs, path, request);
  if (request.retry && !answeredRecently()) {
    const canGoFirst = request.method === 'GET' || request.repeatable;
    if (canGoFirst && !waking) return goFirst(attempt);
    await wakeServer();
  }
  return noticeWhenSlow(() => attempt(timing.timeoutMs));
}

async function sendOnce(timeoutMs, path, { method, body, auth, session }) {
  if (auth) checkSession(session); // the wait can be long
  const headers = { Accept: 'application/json' };
  // A FormData body (the guest CSV upload) keeps the browser's own multipart type.
  const isForm = typeof FormData !== 'undefined' && body instanceof FormData;
  if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json';
  if (auth) {
    const tokens = getTokens();
    if (tokens?.access) headers.Authorization = `Bearer ${tokens.access}`;
  }
  const content = body === undefined || isForm ? body : JSON.stringify(body);
  return fetchWithin(timeoutMs, path, { method, headers, body: content });
}

// Sends the request, and for a GET retries a transport failure or a 502/503/504 with the configured delays.
// After the last retry, a failure is thrown and an unavailable answer is returned for unwrap() to classify.
async function sendWithRetry(path, request) {
  const delays = request.method === 'GET' && request.retry ? timing.retryDelaysMs : [];
  for (let attempt = 0; ; attempt += 1) {
    let res = null;
    let failure = null;
    try {
      res = await send(path, request);
    } catch (err) {
      failure = err;
    }
    const down = failure !== null || isUnavailable(res.status, await readBody(res));
    if (!down) {
      noteAnswer(true);
      return res;
    }
    if (failure?.gaveUp || attempt >= delays.length) {
      noteAnswer(false);
      if (failure) throw failure;
      return res;
    }
    await delay(delays[attempt]);
  }
}

// A body can be read only once, and both the retry and the page need it.
const bodies = new WeakMap();

function readBody(res) {
  if (!bodies.has(res)) bodies.set(res, parseBody(res));
  return bodies.get(res);
}

async function parseBody(res) {
  if (res.status === 204) return null;
  try {
    return await res.json();
  } catch (err) {
    if (err instanceof SyntaxError) return null; // not JSON
    throw err; // the connection was lost before the end
  }
}

async function unwrap(res) {
  if (res.ok) return readBody(res);
  const body = await readBody(res);
  throw new ApiError(res.status, classify(res.status, body), body);
}

let refreshing = null;

// One tab renews at a time: a refresh token works once, so a second tab sending it would end the session.
function oneTabAtATime(work) {
  const locks = globalThis.navigator?.locks;
  return locks ? locks.request('pykaraoke.refresh', work) : work();
}

export const isRefreshing = () => refreshing !== null;

// Resolves when no refresh is on its way. Leaving the page before that loses the new tokens, and the old ones
// are already used.
export async function refreshSettled() {
  while (refreshing) await refreshing.catch(() => {});
}

// Exchanges the refresh token for a new pair. Concurrent callers share one request.
function refreshTokens(session) {
  if (!refreshing) {
    const before = getTokens()?.refresh;
    refreshing = oneTabAtATime(async () => {
      checkSession(session);
      const tokens = getTokens();
      if (!tokens?.refresh) throw new RefreshRefused();
      if (tokens.refresh !== before) return; // another tab renewed while this one waited
      const res = await sendWithRetry('/api/token/refresh/', {
        method: 'POST',
        body: { refresh: tokens.refresh },
        auth: false,
        retry: true,
      });
      const answer = res.ok ? await readBody(res) : null;
      checkSession(session);
      if (getTokens().refresh !== before) return; // renewed elsewhere, in a browser without locks
      if (res.status === 400 || res.status === 401) throw new RefreshRefused();
      if (!answer) {
        await unwrap(res); // throws the outage
        throw networkError(); // a 200 with no tokens in it did not come from the API
      }
      setTokens({ access: answer.access, refresh: answer.refresh });
    }).finally(() => {
      refreshing = null;
    });
  }
  return refreshing;
}

function endSession() {
  clearSession();
  signInRedirect('session-expired');
}

let writes = 0; // changes that succeeded on this page

// Keeps the saved data in step with a live answer. A read that started before a change is already old, and an
// answer that lands after the session changed belongs to someone else.
function keepInStep(path, method, data, asked) {
  if (method !== 'GET') {
    writes += 1;
    eraseAfterWrite(path);
  } else if (writes === asked.writes && sessionId() === asked.session.id && getTokens()) {
    saveAnswer(path, data);
  }
}

// The page belongs to an account that is not signed in any more. Opens it again, and returns the error to throw.
export function sessionReplaced() {
  sessionChangeListener();
  return new SessionReplaced();
}

// Calls the API. `auth: false` for sign-up and sign-in, where a 401 is a wrong password.
// `retry: false` for a request that is sent once, at once (the unavailable page tries again on its own schedule).
// `repeatable: true` for a write that changes nothing when it is sent twice (sign-in): it can wake the server itself.
export async function api(path, options = {}) {
  try {
    return await call(path, options);
  } catch (err) {
    if (err instanceof SessionReplaced) sessionChangeListener();
    throw err;
  }
}

async function call(path, { method = 'GET', body, auth = true, retry = true, repeatable = false }) {
  const asked = { writes, session: currentSession() };
  const request = { method, body, auth, retry, repeatable, session: asked.session };
  let res = await sendWithRetry(path, request);
  if (res.status === 401 && auth) {
    checkSession(asked.session);
    try {
      await refreshTokens(asked.session);
    } catch (err) {
      if (err instanceof RefreshRefused) {
        endSession();
        throw new ApiError(401, 'unauthorized', null);
      }
      // The refresh could not be reached: keep the session and report the outage.
      throw err;
    }
    res = await sendWithRetry(path, request);
    if (res.status === 401) {
      checkSession(asked.session);
      endSession();
      throw new ApiError(401, 'unauthorized', await readBody(res));
    }
  }
  // The server refuses it now, so the copy saved earlier must go too.
  if (auth && method === 'GET' && [403, 404].includes(res.status)) eraseSaved(path);
  const data = await unwrap(res);
  if (auth) keepInStep(path, method, data, asked);
  return data;
}
