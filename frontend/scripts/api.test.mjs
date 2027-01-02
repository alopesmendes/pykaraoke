// Tests for js/api.js. Run with: npm test (from frontend/).
// They use a fake fetch and an in-memory localStorage, so no server is needed.

import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const here = fileURLToPath(new URL('.', import.meta.url));
const { api, ApiError, setSignInRedirect, setTimings, setSlowRequestListener, wakeServer, refreshSettled, setSessionChangeListener } = await import('../js/api.js');
const { setTokens, getTokens, startSession, clearSession } = await import('../js/session.js');

// The API answered `ago` milliseconds ago, so a recent one means no wake-up check.
const serverAnswered = (ago = 0) => localStorage.setItem('pykaraoke.lastAnswer', String(Date.now() - ago));
const TEN_MINUTES = 600_000;
const paths = () => calls.map((c) => new URL(c.url).pathname);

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
    key: (i) => [...store.keys()][i] ?? null,
    get length() { return store.size; },
  };
  calls = [];
  responses = [];
  redirects = [];
  setSignInRedirect((reason) => redirects.push(reason));
  // Fast timings: no waiting between retries, the slow notice and the timeout never fire by accident.
  setTimings({ timeoutMs: 60_000, slowMs: 60_000, retryDelaysMs: [0, 0], wakePollMs: [0], wakePollEveryMs: 0, wakeGiveUpMs: 60_000 });
  serverAnswered();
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
    serverAnswered();
    responses.push(reply(status, {}));
    await assert.rejects(api('/sign-in/', { method: 'POST', body: {}, auth: false }), (err) => err.kind === 'unavailable');
  }
  serverAnswered();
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
  await assert.rejects(api('/api/me/', { auth: false, retry: false }), (err) => err.kind === 'unavailable');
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

// ---- A session that changes while the refresh is on its way ----

// The refresh answers only when the test says so. A request with the old access token gets a 401.
function holdRefresh() {
  let answer;
  const held = new Promise((resolve) => { answer = resolve; });
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), init });
    if (String(url).endsWith('/api/token/refresh/')) return held;
    return init.headers.Authorization === 'Bearer old-access' ? reply(401, {}) : reply(200, { pseudo: 'ana' });
  };
  return answer;
}
const tick = () => new Promise((r) => setTimeout(r, 5));
const NEW_PAIR = { access: 'new-access', refresh: 'new-refresh' };

test('a sign-out during the refresh stays signed out', async () => {
  const answer = holdRefresh();
  const call = api('/api/me/');
  await tick();
  clearSession();
  answer(reply(200, NEW_PAIR));
  await assert.rejects(call, (err) => err.kind === 'unauthorized');
  assert.equal(getTokens(), null);
});

for (const [name, result] of [['accepted', reply(200, NEW_PAIR)], ['refused', reply(401, {})]]) {
  test(`another account that signs in during a refresh keeps its session (${name})`, async () => {
    const answer = holdRefresh();
    const call = api('/api/me/');
    await tick();
    startSession({ access: 'bob-access', refresh: 'bob-refresh' });
    answer(result);
    await assert.rejects(call, (err) => err.kind === 'unauthorized');
    assert.deepEqual(getTokens(), { access: 'bob-access', refresh: 'bob-refresh' });
    assert.equal(calls.length, 2); // nothing is sent again as the other account
  });
}

test('a refresh refused because another tab already renewed uses the new tokens', async () => {
  const answer = holdRefresh();
  const call = api('/api/me/');
  await tick();
  setTokens(NEW_PAIR);
  answer(reply(401, {}));
  assert.deepEqual(await call, { pseudo: 'ana' });
  assert.deepEqual(getTokens(), NEW_PAIR);
  assert.deepEqual(redirects, []);
});

test('refreshSettled waits for a refresh on its way, and never rejects', async () => {
  await refreshSettled();
  const answer = holdRefresh();
  const call = api('/api/me/').catch(() => {});
  await tick();
  let settled = false;
  const wait = refreshSettled().then(() => { settled = true; });
  await tick();
  assert.equal(settled, false);
  answer(reply(401, {}));
  await wait;
  await call;
});

test('an answer that stops halfway is a network error, not an endless wait', async () => {
  setTimings({ timeoutMs: 20, retryDelaysMs: [] });
  globalThis.fetch = async (url, { signal }) => ({
    ok: true,
    status: 200,
    json: () => new Promise((_, reject) => signal.addEventListener('abort', () => reject(new DOMException('', 'AbortError')))),
  });
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'network');
});

test('a change asked by one account is never sent again as another', async () => {
  let changed = 0;
  setSessionChangeListener(() => { changed += 1; });
  let answer;
  globalThis.fetch = (url, init) => {
    calls.push({ url: String(url), init });
    return new Promise((resolve) => { answer = resolve; });
  };
  const call = api('/api/events/e1/participation/', { method: 'POST', body: {} });
  await tick();
  startSession({ access: 'bob-access', refresh: 'bob-refresh' });
  answer(reply(401, {}));
  await assert.rejects(call, (err) => err.kind === 'unauthorized');
  assert.equal(calls.length, 1);
  assert.equal(getTokens().access, 'bob-access');
  assert.equal(changed, 1); // the page is told, so it does not stay open on the first account's data
});

test('a change that waits for the server is not sent when another account signs in meanwhile', async () => {
  setSessionChangeListener(() => {});
  localStorage.removeItem('pykaraoke.lastAnswer');
  let wake;
  globalThis.fetch = (url, init) => {
    calls.push({ url: String(url), init });
    return new Promise((resolve) => { wake = resolve; });
  };
  const call = api('/api/events/e1/participation/', { method: 'POST', body: {} });
  await tick();
  startSession({ access: 'bob-access', refresh: 'bob-refresh' });
  wake(reply(401, {}));
  await assert.rejects(call, (err) => err.kind === 'unauthorized');
  assert.deepEqual(paths(), ['/api/me/']); // the read that goes first
});

test('a late refusal does not end the session of another account', async () => {
  setSessionChangeListener(() => {});
  globalThis.fetch = async (url) => {
    calls.push({ url: String(url) });
    if (String(url).endsWith('/api/token/refresh/')) return reply(200, NEW_PAIR);
    if (calls.length > 2) startSession({ access: 'bob-access', refresh: 'bob-refresh' });
    return reply(401, {});
  };
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'unauthorized');
  assert.equal(getTokens().access, 'bob-access');
  assert.deepEqual(redirects, []);
});

// ---- The wake gate ----

// Some content blockers refuse any call to /health/ (#100).
test('sign-in is sent when /health/ fails', async () => {
  serverAnswered(TEN_MINUTES);
  setTimings({ wakeGiveUpMs: 20, wakePollMs: [], wakePollEveryMs: 5 });
  globalThis.fetch = async (url) => {
    calls.push({ url: String(url) });
    if (String(url).endsWith('/health/')) throw new TypeError('Failed to fetch');
    return reply(200, { access_token: 'a', refresh_token: 'r' });
  };
  const pair = await api('/sign-in/', SIGN_IN);
  assert.equal(pair.access_token, 'a');
  assert.deepEqual(paths(), ['/sign-in/']);
});

test('no file in js/ calls /health/', () => {
  const root = join(here, '..', 'js');
  const offenders = readdirSync(root, { recursive: true })
    .filter((f) => f.endsWith('.js'))
    .filter((f) => /['"`]\/health/.test(readFileSync(join(root, f), 'utf8')));
  assert.deepEqual(offenders, []);
});

const SIGN_IN = { method: 'POST', body: {}, auth: false, repeatable: true };

test('after 10 minutes without an answer, the first request is sent at once and the others wait for it', async () => {
  serverAnswered(TEN_MINUTES);
  let wake;
  responses.push(new Promise((resolve) => { wake = resolve; }));
  responses.push(reply(200, { n: 2 }), reply(200, { n: 3 }));
  const all = Promise.all([api('/api/me/'), api('/api/events/'), api('/api/me/participations/')]);
  await new Promise((r) => setTimeout(r, 5));
  assert.deepEqual(paths(), ['/api/me/']);
  wake(reply(200, { n: 1 }));
  assert.deepEqual(await all, [{ n: 1 }, { n: 2 }, { n: 3 }]);
  assert.deepEqual(paths(), ['/api/me/', '/api/events/', '/api/me/participations/']);
  assert.equal(calls[0].init.headers.Authorization, 'Bearer old-access');
});

test('a 401 answer lets the waiting requests go', async () => {
  serverAnswered(TEN_MINUTES);
  responses.push(reply(401, { detail: 'wrong' }), reply(200, { n: 2 }));
  const [first, second] = await Promise.allSettled([api('/sign-in/', SIGN_IN), api('/api/events/')]);
  assert.equal(first.reason.kind, 'unauthorized');
  assert.deepEqual(second.value, { n: 2 });
  assert.deepEqual(paths(), ['/sign-in/', '/api/events/']);
});

test('a last answer in the future (the clock moved back) still makes one request go first', async () => {
  serverAnswered(-TEN_MINUTES);
  let wake;
  responses.push(new Promise((resolve) => { wake = resolve; }), reply(200, {}));
  const all = Promise.all([api('/api/me/'), api('/api/events/')]);
  await tick();
  assert.equal(calls.length, 1);
  wake(reply(200, {}));
  await all;
});

test('a sign-in that fails while the server starts is sent again', async () => {
  serverAnswered(TEN_MINUTES);
  responses.push(new TypeError('Failed to fetch'), reply(429, null), reply(503, {}), reply(200, { access_token: 'a' }));
  assert.deepEqual(await api('/sign-in/', SIGN_IN), { access_token: 'a' });
  assert.deepEqual(paths(), Array(4).fill('/sign-in/'));
});

test("the host's own page is not an answer of the API", async () => {
  serverAnswered(TEN_MINUTES);
  responses.push(reply(200, null), reply(200, { pseudo: 'ana' }));
  assert.deepEqual(await api('/api/me/'), { pseudo: 'ana' });
});

test('a write waits for a read to be answered, and is sent once', async () => {
  serverAnswered(TEN_MINUTES);
  responses.push(new TypeError('Failed to fetch'), reply(503, {}), reply(401, {}), reply(200, {}));
  await api('/api/events/1/participation/', { method: 'PATCH', body: {} });
  assert.deepEqual(paths(), ['/api/me/', '/api/me/', '/api/me/', '/api/events/1/participation/']);
  assert.equal(calls[0].init.headers.Authorization, undefined);
});

test('a write is sent once when its answer is lost', async () => {
  serverAnswered(TEN_MINUTES);
  responses.push(reply(401, {}), new TypeError('Failed to fetch'));
  await assert.rejects(api('/sign-up/', { method: 'POST', body: {}, auth: false }), (err) => err.kind === 'network');
  assert.deepEqual(paths(), ['/api/me/', '/sign-up/']);
});

test('a token renewal is never the first request to a sleeping server', async () => {
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), init });
    const path = new URL(url).pathname;
    if (path === '/api/token/refresh/') return reply(200, { access: 'new', refresh: 'r2' });
    if (init.headers.Authorization === 'Bearer new') return reply(200, { pseudo: 'ana' });
    if (!init.headers.Authorization) return reply(401, {}); // the read that goes first
    // The 401 body arrives late: the last answer is old by the time the refresh is sent.
    return { ...reply(401, {}), get status() { serverAnswered(TEN_MINUTES); return 401; } };
  };
  assert.deepEqual(await api('/api/events/'), { pseudo: 'ana' });
  assert.deepEqual(paths(), ['/api/events/', '/api/me/', '/api/token/refresh/', '/api/events/']);
});

test('a 429 with no code means the server is waking: the request is sent again', async () => {
  serverAnswered(TEN_MINUTES);
  responses.push(reply(429, null), reply(200, { pseudo: 'ana' }));
  assert.deepEqual(await api('/api/me/'), { pseudo: 'ana' });
  assert.deepEqual(paths(), ['/api/me/', '/api/me/']);
});

test('a GET answered 429 with no code is retried, then is kind "unavailable"', async () => {
  responses.push(reply(429, null), reply(200, { ok: 1 }));
  assert.deepEqual(await api('/api/me/'), { ok: 1 });
  responses.push(reply(429, null), reply(429, {}), reply(429, null));
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'unavailable' && err.status === 429);
});

test('a 429 with a code reaches the page unchanged, with no retry', async () => {
  responses.push(reply(429, { detail: 'Too soon', code: 'too_many_codes' }));
  await assert.rejects(api('/api/me/verification/'), (err) => {
    assert.equal(err.status, 429);
    assert.equal(err.code, 'too_many_codes');
    assert.equal(err.kind, 'server');
    return true;
  });
  assert.equal(calls.length, 1);
});

test('a first request answered 500 lets the others go', async () => {
  serverAnswered(TEN_MINUTES);
  responses.push(reply(500, {}), reply(200, { ok: 1 }));
  const [first, second] = await Promise.allSettled([api('/api/me/'), api('/api/events/')]);
  assert.equal(first.reason.kind, 'server');
  assert.deepEqual(second.value, { ok: 1 });
});

test('after 120 s the error says the server did not answer', async () => {
  serverAnswered(TEN_MINUTES);
  setTimings({ wakeGiveUpMs: 40, wakePollMs: [], wakePollEveryMs: 10 });
  globalThis.fetch = async (url) => { calls.push({ url: String(url) }); throw new TypeError('Failed to fetch'); };
  const started = Date.now();
  await assert.rejects(api('/sign-in/', SIGN_IN), (err) => err.kind === 'network' && !err.offline);
  assert.ok(Date.now() - started < 1000);
  assert.ok(calls.length > 1);
  const { WAKE_GIVE_UP_MS, REQUEST_TIMEOUT_MS } = await import('../js/config.js');
  assert.deepEqual([WAKE_GIVE_UP_MS, REQUEST_TIMEOUT_MS], [120_000, 120_000]);
  for (const [lang, network] of [['fr', /réseau|connexion/i], ['ja', /ネットワーク|接続/]]) {
    const text = JSON.parse(readFileSync(join(here, '..', 'locales', `${lang}.json`), 'utf8'));
    assert.doesNotMatch(text['error.network'], network);
    assert.match(text['error.offline'], network);
  }
});

test('the wait gives up on a first request that is never answered', async () => {
  serverAnswered(TEN_MINUTES);
  setTimings({ wakeGiveUpMs: 20 });
  responses.push('hang');
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'network');
});

test('a server that answers 503 until the end is "unavailable", not "network"', async () => {
  serverAnswered(TEN_MINUTES);
  setTimings({ wakeGiveUpMs: 30, wakePollMs: [], wakePollEveryMs: 10 });
  globalThis.fetch = async () => reply(503, {});
  await assert.rejects(api('/api/me/'), (err) => err.kind === 'unavailable');
});

test('the error is network only when the browser is offline, and then the wait gives up at once', async () => {
  serverAnswered(TEN_MINUTES);
  const before = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  Object.defineProperty(globalThis, 'navigator', { value: { onLine: false }, configurable: true });
  try {
    await assert.rejects(api('/sign-in/', SIGN_IN), (err) => err.kind === 'network' && err.offline);
    assert.equal(calls.length, 0);
  } finally {
    if (before) Object.defineProperty(globalThis, 'navigator', before);
    else delete globalThis.navigator;
  }
});

test('a failed write makes a read go first before the next write', async () => {
  const change = () => api('/api/events/1/participation/', { method: 'PATCH', body: {} });
  responses.push(new TypeError('Failed to fetch'));
  await assert.rejects(change());
  responses.push(reply(401, {}), reply(200, {}));
  await change();
  assert.deepEqual(paths(), ['/api/events/1/participation/', '/api/me/', '/api/events/1/participation/']);
});

test('the unavailable page asks once, at once, whatever the last answer', async () => {
  serverAnswered(TEN_MINUTES);
  responses.push(reply(401, {}));
  await assert.rejects(api('/api/me/', { auth: false, retry: false }), (err) => err.kind === 'unauthorized');
  assert.deepEqual(paths(), ['/api/me/']);
});

test('wakeServer shows the waking notice once for the whole wait', async () => {
  serverAnswered(TEN_MINUTES);
  const seen = [];
  setSlowRequestListener((visible) => seen.push(visible));
  setTimings({ slowMs: 5, wakePollMs: [], wakePollEveryMs: 10 });
  responses.push(reply(503, {}), reply(503, {}), reply(503, {}), reply(401, {}));
  await wakeServer();
  assert.deepEqual(seen, [true, false]);
});

test('no page calls fetch directly', () => {
  const pagesDir = join(here, '..', 'js', 'pages');
  const offenders = readdirSync(pagesDir)
    .filter((f) => f.endsWith('.js'))
    .filter((f) => /\bfetch\s*\(/.test(readFileSync(join(pagesDir, f), 'utf8')));
  assert.deepEqual(offenders, []);
});
