// Tests for js/api.js. Run with: npm test (from frontend/).
// They use a fake fetch and an in-memory localStorage, so no server is needed.

import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const here = fileURLToPath(new URL('.', import.meta.url));
const { api, ApiError, setSignInRedirect, setTimings, setSlowRequestListener } = await import('../js/api.js');
const { setTokens, getTokens } = await import('../js/session.js');

let calls;
let responses;
let redirects;

function reply(status, body) {
  return { status, ok: status >= 200 && status < 300, json: async () => body, headers: new Headers() };
}

beforeEach(() => {
  const store = new Map();
  globalThis.localStorage = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  };
  calls = [];
  responses = [];
  redirects = [];
  setSignInRedirect((reason) => redirects.push(reason));
  // Fast timings: no waiting between retries, the slow notice and the timeout never fire by accident.
  setTimings({ timeoutMs: 60_000, slowMs: 60_000, retryDelaysMs: [0, 0] });
  setSlowRequestListener(() => {});
  globalThis.fetch = async (url, init = {}) => {
    calls.push({ url: String(url), init });
    const next = responses.shift();
    if (next === 'hang') {
      // Never answers, but gives up when the request is aborted, as a real fetch does.
      return new Promise((_, reject) => init.signal.addEventListener('abort', () => reject(new Error('aborted'))));
    }
    if (!next) throw new Error('no fake response queued for ' + url);
    if (next instanceof Error) throw next;
    return next;
  };
  setTokens({ access: 'old-access', refresh: 'old-refresh' });
});

test('sends the Bearer token and parses JSON', async () => {
  responses.push(reply(200, { pseudo: 'ana' }));
  const data = await api('/api/me/');
  assert.deepEqual(data, { pseudo: 'ana' });
  assert.equal(calls[0].init.headers.Authorization, 'Bearer old-access');
  assert.match(calls[0].url, /^http:\/\/localhost:8000\/api\/me\/$/);
});

test('sends no Authorization header when auth is false', async () => {
  responses.push(reply(200, { access: 'a', refresh: 'b' }));
  await api('/sign-in/', { method: 'POST', body: { pseudo: 'ana', password: 'x' }, auth: false });
  assert.equal(calls[0].init.headers.Authorization, undefined);
  assert.equal(calls[0].init.method, 'POST');
  assert.equal(calls[0].init.body, JSON.stringify({ pseudo: 'ana', password: 'x' }));
});

test('on 401: refreshes once, stores the rotated tokens, retries', async () => {
  responses.push(reply(401, { detail: 'expired' }));
  responses.push(reply(200, { access: 'new-access', refresh: 'new-refresh' }));
  responses.push(reply(200, { pseudo: 'ana' }));
  const data = await api('/api/me/');
  assert.deepEqual(data, { pseudo: 'ana' });
  assert.equal(calls.length, 3);
  assert.match(calls[1].url, /\/api\/token\/refresh\/$/);
  assert.equal(calls[2].init.headers.Authorization, 'Bearer new-access');
  assert.deepEqual(getTokens(), { access: 'new-access', refresh: 'new-refresh' });
  assert.deepEqual(redirects, []);
});

test('parallel 401s share one refresh call', async () => {
  responses.push(reply(401, {}), reply(401, {}));
  responses.push(reply(200, { access: 'a2', refresh: 'r2' }));
  responses.push(reply(200, { n: 1 }), reply(200, { n: 2 }));
  const [x, y] = await Promise.all([api('/api/me/'), api('/api/me/participations/')]);
  assert.deepEqual([x, y], [{ n: 1 }, { n: 2 }]);
  const refreshes = calls.filter((c) => /\/api\/token\/refresh\//.test(c.url));
  assert.equal(refreshes.length, 1);
});

test('when the refresh fails: clears the session and sends the user to sign-in with a reason', async () => {
  responses.push(reply(401, {}));
  responses.push(reply(401, { detail: 'revoked' }));
  await assert.rejects(api('/api/me/'), (err) => err instanceof ApiError && err.status === 401);
  assert.equal(getTokens(), null);
  assert.deepEqual(redirects, ['session-expired']);
});

test('a refresh answered 400 also ends the session', async () => {
  responses.push(reply(401, {}));
  responses.push(reply(400, { detail: 'bad token' }));
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'unauthorized');
  assert.equal(getTokens(), null);
  assert.deepEqual(redirects, ['session-expired']);
});

test('a refresh that fails on the network keeps the tokens: an outage is not a sign-out', async () => {
  responses.push(reply(401, {}));
  responses.push(new TypeError('Failed to fetch'));
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'network');
  assert.deepEqual(getTokens(), { access: 'old-access', refresh: 'old-refresh' });
  assert.deepEqual(redirects, []);
});

test('a refresh answered 503 keeps the tokens and surfaces as unavailable', async () => {
  responses.push(reply(401, {}));
  responses.push(reply(503, {}));
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'unavailable');
  assert.deepEqual(getTokens(), { access: 'old-access', refresh: 'old-refresh' });
  assert.deepEqual(redirects, []);
});

test('a 401 on a request without auth does not refresh', async () => {
  responses.push(reply(401, { detail: 'Invalid credentials' }));
  await assert.rejects(api('/sign-in/', { method: 'POST', body: {}, auth: false }), (err) => {
    assert.equal(err.kind, 'unauthorized');
    return true;
  });
  assert.equal(calls.length, 1);
  assert.deepEqual(redirects, []);
});

test('maps status to kind and keeps detail, code and extra fields', async () => {
  responses.push(reply(409, { detail: 'Song already in the playlist', song_id: 7 }));
  await assert.rejects(api('/api/events/1/playlist/'), (err) => {
    assert.equal(err.kind, 'conflict');
    assert.equal(err.status, 409);
    assert.equal(err.detail, 'Song already in the playlist');
    assert.equal(err.body.song_id, 7);
    return true;
  });
});

test('a 400 with field errors keeps the body', async () => {
  responses.push(reply(400, { pseudo: ['This field is required.'] }));
  await assert.rejects(api('/sign-up/', { method: 'POST', body: {}, auth: false }), (err) => {
    assert.equal(err.kind, 'validation');
    assert.deepEqual(err.body.pseudo, ['This field is required.']);
    return true;
  });
});

test('502, 503 and 504 become kind "unavailable"; 500 stays "server"', async () => {
  for (const status of [502, 503, 504]) {
    responses.push(reply(status, {}));
    await assert.rejects(api('/sign-in/', { method: 'POST', body: {}, auth: false }), (err) => err.kind === 'unavailable');
  }
  responses.push(reply(500, {}));
  await assert.rejects(api('/sign-in/', { method: 'POST', body: {}, auth: false }), (err) => err.kind === 'server');
});

test('a network failure becomes kind "network"', async () => {
  responses.push(new TypeError('Failed to fetch'));
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'network');
});

test('a network failure while the browser is offline is kind "network" with offline set', async () => {
  const before = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  Object.defineProperty(globalThis, 'navigator', { value: { onLine: false }, configurable: true });
  try {
    responses.push(new TypeError('Failed to fetch'));
    await assert.rejects(api('/sign-in/', { method: 'POST', body: {}, auth: false }), (err) => {
      assert.equal(err.kind, 'network');
      assert.equal(err.offline, true);
      return true;
    });
  } finally {
    if (before) Object.defineProperty(globalThis, 'navigator', before);
    else delete globalThis.navigator;
  }
});

test('a GET that stays 503 is retried twice, then shows kind "unavailable"', async () => {
  responses.push(reply(503, {}), reply(503, {}), reply(503, {}));
  await assert.rejects(api('/api/me/', { auth: false }), (err) => err.kind === 'unavailable');
  assert.equal(calls.length, 3);
});

test('a GET that hits a network failure is retried and then succeeds', async () => {
  responses.push(new TypeError('Failed to fetch'), reply(200, { pseudo: 'ana' }));
  const data = await api('/api/me/', { auth: false });
  assert.deepEqual(data, { pseudo: 'ana' });
  assert.equal(calls.length, 2);
});

test('a write is never retried, even on a 503', async () => {
  responses.push(reply(503, {}));
  await assert.rejects(api('/api/events/1/participation/', { method: 'PATCH', body: {}, auth: false }), (err) => {
    assert.equal(err.kind, 'unavailable');
    return true;
  });
  assert.equal(calls.length, 1);
});

test('a request with retry: false is sent once, even as a GET', async () => {
  responses.push(reply(503, {}));
  await assert.rejects(api('/health/', { auth: false, retry: false }), (err) => err.kind === 'unavailable');
  assert.equal(calls.length, 1);
});

test('a request with no answer within the timeout becomes kind "network"', async () => {
  setTimings({ timeoutMs: 10 });
  responses.push('hang');
  await assert.rejects(api('/sign-in/', { method: 'POST', body: {}, auth: false }), (err) => err.kind === 'network');
  assert.equal(calls.length, 1);
});

test('a slow request tells the listener to show the waking notice, and hides it when the answer comes', async () => {
  const seen = [];
  setSlowRequestListener((visible) => seen.push(visible));
  setTimings({ slowMs: 5 });
  responses.push(new Promise((resolve) => setTimeout(() => resolve(reply(200, { ok: 1 })), 40)));
  await api('/api/me/', { auth: false });
  assert.deepEqual(seen, [true, false]);
});

test('204 returns null', async () => {
  responses.push(reply(204, null));
  assert.equal(await api('/api/admin/events/1/', { method: 'DELETE' }), null);
});

test('no page calls fetch directly', () => {
  const pagesDir = join(here, '..', 'js', 'pages');
  const offenders = readdirSync(pagesDir)
    .filter((f) => f.endsWith('.js'))
    .filter((f) => /\bfetch\s*\(/.test(readFileSync(join(pagesDir, f), 'utf8')));
  assert.deepEqual(offenders, []);
});
