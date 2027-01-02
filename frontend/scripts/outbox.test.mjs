// Tests for js/outbox.js: what is queued, when it is sent, and what happens to each change. Run with: npm test.

import { test, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const { startSession, clearSession } = await import('../js/session.js');
const { setTimings, setSignInRedirect, setSessionChangeListener } = await import('../js/api.js');

const PARTICIPATION = '/api/events/e1/participation/';
const PLAYLIST = '/api/events/e1/playlist/';
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
// Tokens as the API makes them: the account's permanent id is the `sub` of the access token.
const tokensOf = (id) => ({ access: `h.${Buffer.from(JSON.stringify({ sub: id })).toString('base64url')}.s`, refresh: `r-${id}` });
const reply = (status, body = {}) => ({ status, ok: status < 300, json: async () => body });

let server; // (method, path, body) => reply, a promise of one, or a throw for "no answer"
let calls;
let tabs = [];
let copies = 0;

// Each import with a new address is a new copy of the module: another tab on the same storage.
async function openTab(timing = {}) {
  copies += 1;
  const tab = await import(`../js/outbox.js?tab=${copies}`);
  tab.startOutbox({ waitMs: 30, retryMs: 60_000, ...timing });
  tabs.push(tab);
  return tab;
}

const stored = () => JSON.parse(localStorage.getItem('pykaraoke.outbox') ?? '[]');
const sent = () => calls.filter((line) => !line.startsWith('GET'));
const asleep = () => { throw new TypeError('no answer'); };

beforeEach(() => {
  const store = new Map();
  globalThis.localStorage = {
    getItem: (k) => store.get(k) ?? null,
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
    key: (i) => [...store.keys()][i] ?? null,
    get length() { return store.size; },
  };
  globalThis.window = new EventTarget();
  globalThis.document = new EventTarget();
  document.visibilityState = 'visible';
  let last = Promise.resolve();
  const held = new Map();
  Object.defineProperty(globalThis, 'navigator', {
    configurable: true,
    value: {
      onLine: true,
      locks: {
        request(name, work) {
          last = (held.get(name) ?? Promise.resolve()).then(work, work);
          held.set(name, last.catch(() => {}));
          return last;
        },
      },
    },
  });
  calls = [];
  server = () => reply(200);
  globalThis.fetch = async (url, { method = 'GET', body } = {}) => {
    const path = String(url).replace(/^https?:\/\/[^/]+/, '');
    calls.push(`${method} ${path}`);
    const answer = server(method, path, body && JSON.parse(body));
    // A server that answers anything is awake. One that hangs on a change is awake too. The read that goes first has
    // no token, so it is refused.
    return path === '/api/me/' ? reply(401) : answer;
  };
  setTimings({ retryDelaysMs: [], wakePollMs: [], wakePollEveryMs: 5, wakeGiveUpMs: 1, timeoutMs: 1000, slowMs: 60_000 });
  setSignInRedirect(() => {});
  setSessionChangeListener(() => {});
  startSession(tokensOf('marie'));
});

afterEach(() => {
  tabs.forEach((tab) => tab.stopOutbox());
  tabs = [];
});

// ---- What is queued ----

const CHANGES = [
  ['signup', { body: { invites: 1 } }, `POST ${PARTICIPATION}`],
  ['participation', { body: { intent: 'going', invites: 2 } }, `PATCH ${PARTICIPATION}`],
  ['songAdd', { body: { url: 'https://youtu.be/x' } }, `POST ${PLAYLIST}`],
  ['songEdit', { itemId: 's1', body: { title: 'New' } }, `PATCH ${PLAYLIST}s1/`],
  ['songDelete', { itemId: 's1' }, `DELETE ${PLAYLIST}s1/`],
  ['duetAsk', { itemId: 's1' }, `POST ${PLAYLIST}s1/duet-requests/`],
  ['duetAnswer', { itemId: 'd1', body: { status: 'accepted' } }, `PATCH ${PLAYLIST}duet-requests/d1/`],
];

for (const [kind, change, line] of CHANGES) {
  test(`${kind}: saved while the server sleeps, and sent as ${line}`, async () => {
    const tab = await openTab();
    server = asleep;
    assert.deepEqual(await tab.submit(kind, { eventId: 'e1', name: 'x', ...change }), { sent: false });
    assert.equal(stored().length, 1);
    server = () => reply(200);
    calls = [];
    await tab.flush();
    assert.deepEqual(sent(), [line]);
    assert.deepEqual(stored(), []);
  });
}

test('no other change can be queued', async () => {
  const tab = await openTab();
  await assert.rejects(tab.submit('signIn', { eventId: 'e1' }));
  assert.deepEqual(stored(), []);
  const pages = fileURLToPath(new URL('../js/pages/', import.meta.url));
  const users = readdirSync(pages).filter((file) => readFileSync(pages + file, 'utf8').includes('outbox.js'));
  assert.deepEqual(users.sort(), ['event.js', 'events.js', 'history.js', 'playlist-duets.js', 'playlist.js']);
});

// ---- An awake server ----

test('an answer in time is the answer of the API, and nothing is shown as waiting', async () => {
  const tab = await openTab();
  server = () => reply(201, { placement: 'waiting' });
  let seen = 0;
  tab.watchOutbox({ redraw: () => { seen = Math.max(seen, tab.waitingChanges().length); } });
  const result = await tab.submit('signup', { eventId: 'e1', body: { invites: 0 } });
  assert.deepEqual(result, { sent: true, data: { placement: 'waiting' } });
  assert.equal(seen, 0);
  assert.deepEqual(stored(), []);
});

test('a refusal in time goes to the page, and is not kept', async () => {
  const tab = await openTab();
  server = () => reply(409, { song_id: 's9' });
  await assert.rejects(tab.submit('songAdd', { eventId: 'e1', body: {} }), (err) => err.status === 409);
  assert.deepEqual(stored(), []);
});

test('a slow answer: the change shows as waiting, then leaves and the page is told', async () => {
  const tab = await openTab();
  let answer;
  server = () => new Promise((resolve) => { answer = resolve; });
  let reloads = 0;
  tab.watchOutbox({ reload: () => { reloads += 1; } });
  assert.deepEqual(await tab.submit('songDelete', { eventId: 'e1', itemId: 's1' }), { sent: false });
  assert.equal(tab.waitingChanges('e1').length, 1);
  assert.equal(tab.waitingChanges('e2').length, 0);
  answer(reply(204));
  await wait(5);
  assert.equal(tab.waitingChanges().length, 0);
  assert.equal(reloads, 1);
});

test('a refusal that comes late is kept with its reason until it is dismissed', async () => {
  const tab = await openTab();
  server = asleep;
  await tab.submit('songAdd', { eventId: 'e1', name: 'Take Five', body: {} });
  server = () => reply(400, { code: 'duration_required' });
  await tab.flush();
  await tab.flush();
  assert.equal(sent().filter((line) => line.startsWith('POST')).length, 1); // not sent while asleep, and not again once refused
  const [refused] = tab.refusedChanges();
  assert.equal(refused.name, 'Take Five');
  assert.deepEqual(refused.refused, { status: 400, kind: 'validation', code: 'duration_required', duplicate: false });
  tab.dismiss(refused.id);
  assert.deepEqual(stored(), []);
});

test('a full storage: the change is sent without the queue, as before', async () => {
  const tab = await openTab();
  const { setItem } = localStorage;
  localStorage.setItem = (k, v) => {
    if (k === 'pykaraoke.outbox') throw new Error('full');
    setItem(k, v);
  };
  assert.equal((await tab.submit('songDelete', { eventId: 'e1', itemId: 's1' })).sent, true);
  assert.deepEqual(sent(), [`DELETE ${PLAYLIST}s1/`]);
});

// ---- When it is sent ----

async function leaveTwoWaiting() {
  const tab = await openTab();
  server = asleep;
  await tab.submit('songDelete', { eventId: 'e1', itemId: 's1' });
  await tab.submit('songDelete', { eventId: 'e1', itemId: 's2' });
  server = () => reply(204);
  calls = [];
  return tab;
}
const BOTH = [`DELETE ${PLAYLIST}s1/`, `DELETE ${PLAYLIST}s2/`];

test('the queue is sent in order when the connection returns', async () => {
  await leaveTwoWaiting();
  window.dispatchEvent(new Event('online'));
  await wait(20);
  assert.deepEqual(sent(), BOTH);
});

test('waiting changes are sent after a read answers', async () => {
  const tab = await leaveTwoWaiting();
  await tab.flush();
  assert.deepEqual(calls, ['GET /api/me/', ...BOTH]);
});

test('the queue is sent when the tab becomes visible, not when it is hidden', async () => {
  await leaveTwoWaiting();
  document.visibilityState = 'hidden';
  document.dispatchEvent(new Event('visibilitychange'));
  await wait(20);
  assert.deepEqual(sent(), []);
  document.visibilityState = 'visible';
  document.dispatchEvent(new Event('visibilitychange'));
  await wait(20);
  assert.deepEqual(sent(), BOTH);
});

test('the queue is sent when a page opens', async () => {
  (await leaveTwoWaiting()).stopOutbox();
  await openTab();
  await wait(20);
  assert.deepEqual(sent(), BOTH);
});

test('the queue is tried again at each interval while something waits, and only then', async () => {
  const config = await import('../js/config.js');
  assert.equal(config.QUEUE_RETRY_MS, 60_000);
  assert.equal(config.QUEUE_WAIT_MS, 4_000);
  (await leaveTwoWaiting()).stopOutbox();
  server = asleep;
  await openTab({ retryMs: 15 });
  await wait(40);
  assert.ok(calls.length >= 2, 'it keeps trying');
  server = () => reply(204);
  await wait(40);
  assert.deepEqual(stored(), []);
  calls = [];
  await wait(40);
  assert.deepEqual(calls, []);
});

test('an outage keeps the change and stops there, so the order holds', async () => {
  const tab = await leaveTwoWaiting();
  server = (method) => (method === 'DELETE' ? reply(503) : reply(200));
  await tab.flush();
  assert.deepEqual(sent(), [BOTH[0]]);
  assert.equal(stored().length, 2);
});

test('two open tabs never send the same change twice', async () => {
  const first = await leaveTwoWaiting();
  const second = await openTab();
  server = async () => { await wait(5); return reply(204); };
  await Promise.all([first.flush(), second.flush()]);
  assert.deepEqual(sent(), BOTH);
});

test('a change that another tab sent counts as sent for the page that asked', async () => {
  const tab = await openTab();
  const other = await openTab();
  let answer;
  server = () => new Promise((resolve) => { answer = resolve; });
  other.submit('songDelete', { eventId: 'e1', itemId: 's0' });
  await wait(2);
  const result = tab.submit('songDelete', { eventId: 'e1', itemId: 's1' });
  server = () => reply(204);
  answer(reply(204));
  assert.equal((await result).sent, true);
  assert.equal(sent().length, 2);
});

// ---- A newer sign-up change ----

const change = (tab, signedUp, body) => tab.submitParticipation({ eventId: 'e1', name: 'Jazz', signedUp, body });

test('a newer participation change replaces the unsent one for the same event only', async () => {
  const tab = await openTab();
  server = asleep;
  await change(tab, true, { intent: 'going', invites: 1 });
  await tab.submitParticipation({ eventId: 'e2', signedUp: true, body: { invites: 3 } });
  await change(tab, true, { invites: 2 });
  assert.deepEqual(stored().map((e) => [e.eventId, e.body]), [['e1', { intent: 'going', invites: 2 }], ['e2', { invites: 3 }]]);
});

test('guests changed on a waiting sign-up: it is still one sign-up', async () => {
  const tab = await openTab();
  server = asleep;
  await change(tab, false, { intent: 'going', invites: 0 });
  await change(tab, false, { intent: 'going', invites: 2 });
  assert.deepEqual(stored().map((e) => [e.kind, e.body]), [['signup', { invites: 2 }]]);
  assert.deepEqual(tab.waitingParticipation('e1'), { intent: 'going', invites: 2 });
});

test('cancelling a sign-up that was never sent sends nothing', async () => {
  const tab = await openTab();
  server = asleep;
  await change(tab, false, { intent: 'going', invites: 0 });
  assert.deepEqual(await change(tab, false, { intent: 'not_going' }), { sent: false, dropped: true });
  assert.deepEqual(stored(), []);
  assert.equal(tab.waitingParticipation('e1'), null);
});

test('cancelling a sign-up that may have arrived is sent after it', async () => {
  const tab = await openTab();
  server = (method) => (method === 'POST' ? asleep() : reply(200));
  await change(tab, false, { intent: 'going', invites: 0 });
  server = asleep;
  await change(tab, false, { intent: 'not_going' });
  assert.deepEqual(stored().map((e) => e.kind), ['signup', 'participation']);
  assert.equal(tab.waitingParticipation('e1').intent, 'not_going');
});

// ---- A lost answer ----

// The server applies the change, but the answer never arrives. Then the resend gets `status`.
async function loseTheAnswer(kind, details, status, body, reads) {
  const tab = await openTab();
  server = (method) => (method === 'GET' ? reply(200) : asleep());
  await tab.submit(kind, { eventId: 'e1', name: 'x', ...details });
  server = (method, path) => (method === 'GET' ? reads(path) : reply(status, body));
  await tab.flush();
  return tab;
}
const songs = (...results) => () => reply(200, { count: results.length, results });

test('a resent sign-up answered 409 worked when the sign-up is there as asked', async () => {
  await loseTheAnswer('signup', { body: { invites: 1 } }, 409, {}, () => reply(200, { intent: 'going', invites: 1 }));
  assert.deepEqual(stored(), []);
});

test('a resent sign-up answered 409 is refused when there is no such sign-up', async () => {
  const tab = await loseTheAnswer('signup', { body: { invites: 1 } }, 409, {}, () => reply(404));
  assert.equal(tab.refusedChanges().length, 1);
});

test('a resent song answered 409 worked only when the song there is mine', async () => {
  await loseTheAnswer('songAdd', { body: {} }, 409, { song_id: 's1' }, songs({ id: 's1', is_mine: true }));
  assert.deepEqual(stored(), []);
  const tab = await loseTheAnswer('songAdd', { body: {} }, 409, { song_id: 's1' }, songs({ id: 's1', is_mine: false }));
  assert.equal(tab.refusedChanges()[0].refused.duplicate, true);
});

test('a resent delete answered 404 worked when the song is gone, not when the evening is closed', async () => {
  await loseTheAnswer('songDelete', { itemId: 's1' }, 404, {}, songs({ id: 's2' }));
  assert.deepEqual(stored(), []);
  const tab = await loseTheAnswer('songDelete', { itemId: 's1' }, 404, {}, () => reply(404));
  assert.equal(tab.refusedChanges().length, 1);
});

test('the song is looked for on every page of the playlist', async () => {
  const page = (path) => reply(200, {
    count: 60,
    results: path.includes('page=2') ? [{ id: 's1', is_mine: true }] : Array.from({ length: 50 }, (_, i) => ({ id: `x${i}` })),
  });
  await loseTheAnswer('songAdd', { body: {} }, 409, { song_id: 's1' }, page);
  assert.deepEqual(stored(), []);
});

test('a resent duet ask answered 409 worked', async () => {
  await loseTheAnswer('duetAsk', { itemId: 's1' }, 409, {}, () => reply(200));
  assert.deepEqual(stored(), []);
});

test('the state cannot be read: the change stays, to be decided later', async () => {
  await loseTheAnswer('signup', { body: { invites: 1 } }, 409, {}, () => reply(503));
  assert.equal(stored().length, 1);
  assert.equal(stored()[0].refused, null);
});

// ---- Accounts ----

test('a change is never sent by another account, and its own account finds it again', async () => {
  (await leaveTwoWaiting()).stopOutbox();
  clearSession();
  assert.equal(stored().length, 2, 'an ended session keeps it');
  startSession(tokensOf('bob'));
  const bob = await openTab();
  await bob.flush();
  assert.deepEqual(sent(), []);
  assert.equal(bob.waitingChanges().length, 0);
  bob.discardAll();
  bob.stopOutbox();
  assert.equal(stored().length, 2, 'signing out removes only the changes of that account');
  startSession(tokensOf('marie'));
  await openTab();
  await wait(20);
  assert.deepEqual(sent(), BOTH);
});

test('a tab left open on one account sends nothing once another signed in', async () => {
  const tab = await leaveTwoWaiting();
  let reopened = 0;
  setSessionChangeListener(() => { reopened += 1; });
  startSession(tokensOf('bob'));
  await tab.flush();
  assert.deepEqual(sent(), []);
  assert.equal(stored().length, 2);
  assert.equal(reopened, 1, 'the page opens again for the session that is there now');
});

test('a page that was still opening when another account signed in sends nothing for it', async () => {
  (await leaveTwoWaiting()).stopOutbox();
  copies += 1;
  const tab = await import(`../js/outbox.js?tab=${copies}`); // the page loads as Marie, and waits for her profile
  tabs.push(tab);
  startSession(tokensOf('bob'));
  tab.startOutbox({ waitMs: 30 });
  await wait(20);
  assert.deepEqual(sent(), []);
  assert.equal(stored().length, 2);
});

test('a change made before the page has finished opening is queued and sent', async () => {
  copies += 1;
  const tab = await import(`../js/outbox.js?tab=${copies}`);
  const result = tab.submit('songAdd', { eventId: 'e1', body: {} });
  assert.equal(stored()[0].owner, 'marie');
  assert.equal((await result).sent, true);
});

test('a tab left open after a sign-out keeps no new change, and opens again', async () => {
  const tab = await openTab();
  let reopened = 0;
  setSessionChangeListener(() => { reopened += 1; });
  clearSession();
  await assert.rejects(tab.submit('songDelete', { eventId: 'e1', itemId: 's1' }), (err) => err.kind === 'unauthorized');
  assert.deepEqual(stored(), []);
  assert.equal(reopened, 1);
});

test('the same person who signs in again in another tab can go on in this one', async () => {
  const tab = await leaveTwoWaiting();
  startSession(tokensOf('marie'));
  await tab.flush();
  assert.deepEqual(sent(), BOTH);
});

test('another account that signs in during the check of a resend does not decide for the first one', async () => {
  for (const there of [reply(200, { intent: 'going', invites: 1 }), reply(404)]) {
    localStorage.removeItem('pykaraoke.outbox');
    startSession(tokensOf('marie'));
    await loseTheAnswer('signup', { body: { invites: 1 } }, 409, {}, (path) => {
      if (path.endsWith('/participation/')) startSession(tokensOf('bob'));
      return there;
    });
    assert.deepEqual(stored().map((c) => [c.owner, c.refused]), [['marie', null]]);
  }
});

test('a page whose account is gone is told so, and opens again', async () => {
  const tab = await openTab();
  let reopened = 0;
  setSessionChangeListener(() => { reopened += 1; });
  assert.equal(tab.ownerIsHere(), true);
  startSession(tokensOf('bob'));
  assert.equal(tab.ownerIsHere(), false);
  assert.equal(reopened, 1);
});

// ---- Storage that is damaged or full ----

test('what is not a known change does not outlive the clean-up', async () => {
  const tab = await openTab();
  localStorage.setItem('pykaraoke.outbox', '[{"kind":"old","owner":"marie","name":"Take Five","savedAt":1}]');
  tab.eraseOldChanges();
  assert.equal(localStorage.getItem('pykaraoke.outbox'), null);
});

for (const content of ['{}', '5', '"x"', '[null]', 'not json', '[{"kind":"old","owner":"marie","savedAt":1,"refused":{}}]']) {
  test(`damaged content is ignored: ${content}`, async () => {
    localStorage.setItem('pykaraoke.outbox', content);
    const tab = await openTab();
    tab.eraseOldChanges();
    assert.deepEqual([tab.waitingChanges(), tab.refusedChanges()], [[], []]);
    assert.equal((await tab.submit('songDelete', { eventId: 'e1', itemId: 's1' })).sent, true);
  });
}

// The browser stores nothing more, but a shorter list still fits.
function fillStorage() {
  const { setItem } = localStorage;
  localStorage.setItem = (k, v) => {
    if (k === 'pykaraoke.outbox' && v.length > (localStorage.getItem(k) ?? '').length) throw new Error('full');
    setItem(k, v);
  };
}

test('a refusal that cannot be stored does not send the change again and again', async () => {
  const tab = await leaveTwoWaiting();
  fillStorage();
  server = () => reply(403);
  await tab.flush();
  assert.ok(sent().length <= 2, `${sent().length} requests`);
});

test('full storage with an older change waiting: the new one is refused, so the order holds', async () => {
  const tab = await leaveTwoWaiting();
  fillStorage();
  await assert.rejects(tab.submit('songDelete', { eventId: 'e1', itemId: 's3' }));
  assert.ok(!sent().includes(`DELETE ${PLAYLIST}s3/`));
});

test('a change thrown away while it is being sent does not come back', async () => {
  const tab = await openTab();
  let answer;
  server = () => new Promise((resolve) => { answer = resolve; });
  await tab.submit('songDelete', { eventId: 'e1', itemId: 's1' });
  tab.discardAll();
  answer(reply(503));
  await wait(5);
  assert.deepEqual(stored(), []);
});

test('changes older than 7 days are erased, whoever made them', async () => {
  const tab = await leaveTwoWaiting();
  const DAY = 86_400_000;
  tab.eraseOldChanges(Date.now() + 6 * DAY);
  assert.equal(stored().length, 2);
  tab.eraseOldChanges(Date.now() - 60_000); // the clock was set back a little: nothing is lost
  assert.equal(stored().length, 2);
  tab.eraseOldChanges(Date.now() + 7 * DAY + 1000);
  assert.deepEqual(stored(), []);
});
