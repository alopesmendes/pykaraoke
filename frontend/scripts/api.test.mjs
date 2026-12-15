// Tests for js/api.js. Run with: npm test (from frontend/).
// They use a fake fetch and an in-memory localStorage, so no server is needed.

import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const here = fileURLToPath(new URL('.', import.meta.url));
const { api, ApiError, setSignInRedirect } = await import('../js/api.js');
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
  globalThis.fetch = async (url, init = {}) => {
    calls.push({ url: String(url), init });
    const next = responses.shift();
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

test('a network failure becomes kind "network"', async () => {
  responses.push(new TypeError('Failed to fetch'));
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'network');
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
