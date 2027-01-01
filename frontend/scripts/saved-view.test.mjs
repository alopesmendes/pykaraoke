// Tests for js/ui/saved-view.js: saved data first, then live data. Run with: npm test (from frontend/).
// The page around it is checked in a browser by scripts/offline.e2e.mjs.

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

const { setTimings } = await import('../js/api.js');
const { setTokens } = await import('../js/session.js');
const { readSaved, saveAnswer } = await import('../js/data-cache.js');
const { readAllSaved, showSavedThenLive } = await import('../js/ui/saved-view.js');

const node = () => ({ append() {}, remove() {}, setAttribute() {}, addEventListener() {}, textContent: '' });
const read = async (get) => ({ events: await get('/api/events/'), mine: await get('/api/me/participations/') });

let answers;
let drawn;
let reloads;
let error;
const draw = (data) => drawn.push(data);

beforeEach(() => {
  store.clear();
  setTokens({ access: 'a', refresh: 'r' });
  setTimings({ retryDelaysMs: [] });
  localStorage.setItem('pykaraoke.lastAnswer', String(Date.now()));
  drawn = [];
  reloads = 0;
  error = {};
  answers = { '/api/events/': [200, ['live']], '/api/me/participations/': [200, []] };
  globalThis.document = { createElement: node, querySelector: () => null };
  globalThis.location = { pathname: '/events.html', search: '', hostname: 'localhost', reload: () => { reloads += 1; } };
  globalThis.fetch = async (url) => {
    const [status, body] = answers[new URL(url).pathname];
    return { status, ok: status < 300, json: async () => body };
  };
});

test('saved data is used only when every part is saved, and carries the oldest date', async () => {
  saveAnswer('/api/events/', ['saved'], Date.now() - 1000);
  assert.equal(await readAllSaved(read), null);
  const older = Date.now() - 5000;
  saveAnswer('/api/me/participations/', [], older);
  const saved = await readAllSaved(read);
  assert.deepEqual(saved.data, { events: ['saved'], mine: [] });
  assert.equal(saved.savedAt, older);
});

test('draws the saved data, then the live data', async () => {
  saveAnswer('/api/events/', ['saved']);
  saveAnswer('/api/me/participations/', []);
  await showSavedThenLive({ read, draw }, error);
  assert.deepEqual(drawn.map((d) => d.events[0]), ['saved', 'live']);
});

test('draws once when nothing changed', async () => {
  saveAnswer('/api/events/', ['live']);
  saveAnswer('/api/me/participations/', []);
  await showSavedThenLive({ read, draw }, error);
  assert.equal(drawn.length, 1);
});

test('with nothing saved, draws the live data only', async () => {
  await showSavedThenLive({ read, draw }, error);
  assert.deepEqual(drawn.map((d) => d.events[0]), ['live']);
});

test('a refusal erases everything the page had saved, then opens the page again', async () => {
  saveAnswer('/api/events/', ['saved']);
  saveAnswer('/api/me/participations/', []);
  answers['/api/me/participations/'] = [404, { detail: 'no' }];
  await showSavedThenLive({ read, draw }, error);
  assert.equal(reloads, 1);
  assert.equal(readSaved('/api/events/'), null);
});

test('a refusal with nothing saved shows the message and never reloads', async () => {
  answers['/api/events/'] = [404, { detail: 'no' }];
  await showSavedThenLive({ read, draw }, error);
  assert.equal(reloads, 0);
  assert.equal(error.hidden, false);
});
