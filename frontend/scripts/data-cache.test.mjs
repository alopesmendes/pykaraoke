// Tests for js/data-cache.js and how api() and the session use it. Run with: npm test (from frontend/).

import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';

const store = new Map();
globalThis.localStorage = {
  getItem: (k) => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: (k) => store.delete(k),
  key: (i) => [...store.keys()][i] ?? null,
  get length() { return store.size; },
};

const { api, setSignInRedirect, setTimings } = await import('../js/api.js');
const { clearSession, setTokens, startSession } = await import('../js/session.js');
const { readSaved, saveAnswer, eraseExpired, SAVED_MAX_AGE_MS } = await import('../js/data-cache.js');

const EVENT = '/api/events/e1/';
const ALLOWED = [
  '/api/me/',
  '/api/me/participations/',
  '/api/events/',
  EVENT,
  `${EVENT}participation/`,
  `${EVENT}playlist/?page=1&page_size=20`,
  `${EVENT}playlist/budget/`,
];

let responses;
function reply(status, body) {
  return { status, ok: status >= 200 && status < 300, json: async () => body, headers: new Headers() };
}

beforeEach(() => {
  store.clear();
  responses = [];
  setSignInRedirect(() => {});
  setTimings({ retryDelaysMs: [] });
  localStorage.setItem('pykaraoke.lastAnswer', String(Date.now()));
  setTokens({ access: 'a', refresh: 'r' });
  globalThis.fetch = async () => responses.shift();
});

for (const path of ALLOWED) {
  test(`a read of ${path} is saved`, async () => {
    responses.push(reply(200, { pseudo: 'marie' }));
    await api(path);
    assert.deepEqual(readSaved(path).data, { pseudo: 'marie' });
  });
}

for (const path of [
  '/api/admin/participants/',
  '/api/admin/events/',
  '/api/admin/events/e1/participations/',
  '/api/me/verification/',
  `${EVENT}playlist/duet-requests/`,
  '/health/',
]) {
  test(`a read of ${path} is never saved`, async () => {
    responses.push(reply(200, { fullname: 'Marie Curie' }));
    await api(path);
    assert.equal(readSaved(path), null);
    assert.doesNotMatch(JSON.stringify([...store]), /Curie/);
  });
}

test('the saved profile has no full name, and the caller still gets it', async () => {
  responses.push(reply(200, { pseudo: 'marie', fullname: 'Marie Curie', is_staff: false }));
  const me = await api('/api/me/');
  assert.equal(me.fullname, 'Marie Curie');
  assert.deepEqual(readSaved('/api/me/').data, { pseudo: 'marie', is_staff: false });
  assert.doesNotMatch(JSON.stringify([...store]), /Curie/);
});

test('a profile read with a query, or with new fields, still keeps only the listed fields', () => {
  saveAnswer('/api/me/?x=1', { pseudo: 'marie', fullname: 'Marie Curie', email: 'm@example.org', role: 'guest' });
  assert.deepEqual(readSaved('/api/me/?x=1').data, { pseudo: 'marie', role: 'guest' });
});

test('an id that hides another route is not saved', () => {
  saveAnswer('/api/events/e1%2Fplaylist%2Fduet-requests/', [1]);
  assert.equal(readSaved('/api/events/e1%2Fplaylist%2Fduet-requests/'), null);
});

test('data dated in the future (the clock moved back) is not used', () => {
  saveAnswer('/api/events/', [], 5000);
  assert.equal(readSaved('/api/events/', 1000), null);
});

test('an answer for one account is not saved after another signs in', async () => {
  let answer;
  globalThis.fetch = () => new Promise((resolve) => { answer = resolve; });
  const pending = api('/api/me/');
  await new Promise((r) => setTimeout(r, 0));
  startSession({ access: 'bob', refresh: 'bob' });
  answer(reply(200, { pseudo: 'marie' }));
  await pending;
  assert.equal(readSaved('/api/me/'), null);
});

test('saved data keeps the time it was saved', () => {
  saveAnswer('/api/events/', [], 1000);
  assert.equal(readSaved('/api/events/', 2000).savedAt, 1000);
});

test('data older than 7 days is not read, and is erased', () => {
  saveAnswer('/api/events/', [], 0);
  assert.equal(SAVED_MAX_AGE_MS, 7 * 24 * 3600 * 1000);
  assert.notEqual(readSaved('/api/events/', SAVED_MAX_AGE_MS - 1), null);
  assert.equal(readSaved('/api/events/', SAVED_MAX_AGE_MS), null);
  assert.equal([...store.keys()].filter((k) => k.includes('/api/events/')).length, 0);
});

test('eraseExpired removes old entries of pages nobody opens again, and keeps the rest', () => {
  saveAnswer(EVENT, { old: true }, 0);
  saveAnswer('/api/events/', [], SAVED_MAX_AGE_MS);
  eraseExpired(SAVED_MAX_AGE_MS + 1);
  assert.equal([...store.keys()].some((k) => k.includes(EVENT)), false);
  assert.notEqual(readSaved('/api/events/', SAVED_MAX_AGE_MS + 1), null);
});

test('an entry that cannot be read counts as not saved', () => {
  saveAnswer('/api/events/', []);
  const key = [...store.keys()].find((k) => k.includes('/api/events/'));
  store.set(key, '{broken');
  assert.equal(readSaved('/api/events/'), null);
});

test('full storage does not break the page', async () => {
  const { setItem } = localStorage;
  localStorage.setItem = () => { throw new Error('QuotaExceededError'); };
  try {
    responses.push(reply(200, [1]));
    assert.deepEqual(await api('/api/events/'), [1]);
  } finally {
    localStorage.setItem = setItem;
  }
});

test('ending the session erases the saved data and leaves the language', () => {
  store.set('pykaraoke.lang', 'ja');
  saveAnswer('/api/events/', []);
  saveAnswer('/api/me/', { pseudo: 'marie' });
  clearSession();
  assert.equal(readSaved('/api/events/'), null);
  assert.equal(readSaved('/api/me/'), null);
  assert.equal(store.get('pykaraoke.lang'), 'ja');
});

test('a refused refresh erases the saved data', async () => {
  saveAnswer('/api/events/', []);
  responses.push(reply(401, {}), reply(401, {}));
  await assert.rejects(api('/api/me/'));
  assert.equal(readSaved('/api/events/'), null);
});

test('a new sign-in erases the data of the account before', () => {
  saveAnswer('/api/me/', { pseudo: 'marie' });
  startSession({ access: 'b', refresh: 's' });
  assert.equal(readSaved('/api/me/'), null);
});

test('an answer that lands after sign-out is not saved', async () => {
  let answer;
  globalThis.fetch = () => new Promise((resolve) => { answer = resolve; });
  const pending = api('/api/events/');
  await new Promise((r) => setTimeout(r, 0));
  clearSession();
  answer(reply(200, [1]));
  await pending;
  assert.equal(readSaved('/api/events/'), null);
});

for (const status of [403, 404]) {
  test(`a live ${status} erases that entry and what is under it, and nothing else`, async () => {
    for (const path of ALLOWED) saveAnswer(path, { n: 1 });
    responses.push(reply(status, { detail: 'no' }));
    await assert.rejects(api(`${EVENT}playlist/?page=1&page_size=20`));
    assert.equal(readSaved(`${EVENT}playlist/?page=1&page_size=20`), null);
    assert.equal(readSaved(`${EVENT}playlist/budget/`), null);
    assert.notEqual(readSaved(EVENT), null);
    assert.notEqual(readSaved('/api/events/'), null);
  });
}

test('an outage keeps the saved data', async () => {
  saveAnswer('/api/events/', [1]);
  responses.push(reply(503, {}));
  await assert.rejects(api('/api/events/'));
  assert.deepEqual(readSaved('/api/events/').data, [1]);
});

test('a participation change erases what it made wrong', async () => {
  for (const path of ALLOWED) saveAnswer(path, { n: 1 });
  responses.push(reply(200, {}));
  await api(`${EVENT}participation/`, { method: 'PATCH', body: {} });
  for (const path of ALLOWED.filter((p) => p !== '/api/me/')) assert.equal(readSaved(path), null, path);
  assert.notEqual(readSaved('/api/me/'), null);
});

test('a song change erases the playlist only, and a duet ask erases nothing', async () => {
  for (const path of ALLOWED) saveAnswer(path, { n: 1 });
  responses.push(reply(201, {}));
  await api(`${EVENT}playlist/s1/duet-requests/`, { method: 'POST' });
  assert.notEqual(readSaved(`${EVENT}playlist/budget/`), null);
  responses.push(reply(204, null));
  await api(`${EVENT}playlist/s1/`, { method: 'DELETE' });
  assert.equal(readSaved(`${EVENT}playlist/budget/`), null);
  assert.notEqual(readSaved(EVENT), null);
});

test('a read that started before a change does not save its old answer', async () => {
  let answerRead;
  globalThis.fetch = (url, init) => (init.method === 'GET'
    ? new Promise((resolve) => { answerRead = resolve; })
    : Promise.resolve(reply(200, {})));
  const read = api(`${EVENT}participation/`);
  await new Promise((r) => setTimeout(r, 0));
  await api(`${EVENT}participation/`, { method: 'PATCH', body: {} });
  answerRead(reply(200, { intent: 'old' }));
  await read;
  assert.equal(readSaved(`${EVENT}participation/`), null);
});
