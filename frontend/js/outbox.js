// The outbox: changes saved in the browser first, then sent in order. A change made while the server sleeps is
// kept, shown as waiting, and sent when the server answers.
//
// - Only the kinds in KINDS can be queued. Sign-in, passwords, verification and admin actions never are.
// - A change belongs to the account that made it. Another account never sends it, or sees it.
// - Changes are sent only while a page of the site is open: iPhone and Firefox have no way to do it later.
// - The server decides everything, with the time the change arrives.

import { PREVIEW, QUEUE_RETRY_MS, QUEUE_WAIT_MS } from './config.js';
import { api, ApiError, sessionReplaced, wakeServer } from './api.js';
import { SAVED_MAX_AGE_MS } from './data-cache.js';
import { accountId } from './session.js';

const KEY = 'pykaraoke.outbox';
const PAGE_SIZE = 50; // the most the playlist route returns
const NO_ANSWER = ['network', 'unavailable', 'unauthorized']; // the change was not decided, so it stays

// ---- The kinds: how each is sent, and how to tell that an earlier try worked when its answer was lost ----

const eventPath = (c) => `/api/events/${encodeURIComponent(c.eventId)}`;
const participationPath = (c) => `${eventPath(c)}/participation/`;
const playlistPath = (c) => `${eventPath(c)}/playlist/`;
const songPath = (c) => `${playlistPath(c)}${encodeURIComponent(c.itemId)}/`;

const never = async () => false;

async function participationIsAsAsked(change) {
  const now = await api(participationPath(change));
  return Object.entries(wantedParticipation(change)).every(([name, value]) => now[name] === value);
}

async function findSong(change, id) {
  for (let page = 1; ; page += 1) {
    const { count, results } = await api(`${playlistPath(change)}?page=${page}&page_size=${PAGE_SIZE}`);
    const song = results.find((s) => s.id === id);
    if (song || page * PAGE_SIZE >= count) return song ?? null;
  }
}

const KINDS = {
  signup: { method: 'POST', path: participationPath, worked: participationIsAsAsked },
  participation: { method: 'PATCH', path: participationPath, worked: participationIsAsAsked },
  songAdd: {
    method: 'POST',
    path: playlistPath,
    worked: async (change, err) => Boolean(err.body?.song_id && (await findSong(change, err.body.song_id))?.is_mine),
  },
  songEdit: { method: 'PATCH', path: songPath, worked: never },
  songDelete: { method: 'DELETE', path: songPath, worked: async (change) => !(await findSong(change, change.itemId)) },
  duetAsk: {
    method: 'POST',
    path: (c) => `${songPath(c)}duet-requests/`,
    worked: async (change, err) => err.status === 409, // already asked
  },
  duetAnswer: {
    method: 'PATCH',
    path: (c) => `${playlistPath(c)}duet-requests/${encodeURIComponent(c.itemId)}/`,
    worked: never,
  },
};

const send = (change) => api(KINDS[change.kind].path(change), { method: KINDS[change.kind].method, body: change.body });

// ---- Storage. A change: { id, owner, kind, eventId, itemId, body, name, savedAt, sent, refused } ----

// The account this page was opened for, read as the page loads. Another tab can sign someone else in later, and then
// nothing more is queued or sent from here.
const owner = accountId();
const ownerIsGone = () => accountId() !== owner;

// False when the page's account is not signed in any more: the page is opening again for the one that is.
export function ownerIsHere() {
  if (!ownerIsGone()) return true;
  sessionReplaced();
  return false;
}
let timing = { waitMs: QUEUE_WAIT_MS, retryMs: QUEUE_RETRY_MS };

// Anything that is not a change this version knows is left out, so it cannot break a page.
function isChange(c) {
  return typeof c?.owner === 'string' && Object.hasOwn(KINDS, c.kind) && Number.isFinite(c.savedAt);
}

function readAll() {
  try {
    return JSON.parse(localStorage.getItem(KEY)).filter(isChange);
  } catch {
    return [];
  }
}

// Returns false when the browser refuses to store it.
function writeAll(changes) {
  try {
    if (changes.length > 0) localStorage.setItem(KEY, JSON.stringify(changes));
    else localStorage.removeItem(KEY);
  } catch {
    return false;
  }
  return true;
}

// Both work on what is stored now, so a change removed meanwhile does not come back.
const patch = (id, fields) => writeAll(readAll().map((c) => (c.id === id ? { ...c, ...fields } : c)));
const remove = (id) => writeAll(readAll().filter((c) => c.id !== id));

const mine = () => readAll().filter((c) => c.owner === owner);
const unsent = () => mine().filter((c) => !c.refused);

// ---- What pages read ----

const waiters = new Map(); // id → the submit() call still waiting for a quick answer
const watchers = new Set();

// The changes to show as waiting. One sent a moment ago is not among them: the answer is probably on its way.
export function waitingChanges(eventId = null) {
  return unsent().filter((c) => !waiters.has(c.id) && (eventId === null || c.eventId === eventId));
}

// Every change that would be lost by signing out now, the ones sent a moment ago included.
export const unsentCount = () => unsent().length;

export function refusedChanges() {
  return mine().filter((c) => c.refused);
}

const wantedParticipation = (change) => (change.kind === 'signup' ? { intent: 'going', ...change.body } : change.body);
const isParticipation = (change) => change.kind === 'signup' || change.kind === 'participation';

// What the sign-up becomes once the waiting changes arrive, or null when none waits.
export function waitingParticipation(eventId) {
  const changes = waitingChanges(eventId).filter(isParticipation);
  return changes.length > 0 ? Object.assign({}, ...changes.map(wantedParticipation)) : null;
}

// `redraw` runs at each change of the queue. `reload` runs when a waiting change left it, sent or refused: what the
// page shows is out of date.
export function watchOutbox({ redraw = () => {}, reload = () => {} }) {
  let before = waitingChanges().map((c) => c.id);
  watchers.add(() => {
    const now = waitingChanges().map((c) => c.id);
    const left = before.some((id) => !now.includes(id));
    before = now;
    redraw();
    if (left) reload();
  });
}

const notify = () => watchers.forEach((watcher) => watcher());

// ---- Adding a change ----

function release(id, settle) {
  const waiter = waiters.get(id);
  if (!waiter) return;
  waiters.delete(id);
  clearTimeout(waiter.timer);
  settle(waiter);
}

const stopWaiting = (id) => release(id, (waiter) => waiter.resolve({ sent: false }));
const stopAllWaiting = () => [...waiters.keys()].forEach(stopWaiting);

// Saves the change and sends it. Resolves { sent: true, data } with the API's answer, or { sent: false } when there
// is none soon: the change waits. A refusal that comes soon is thrown, as api() does, and is not kept.
export async function submit(kind, { eventId, itemId = null, body, name = '' }, replaces = null) {
  if (!Object.hasOwn(KINDS, kind)) throw new Error(`${kind} cannot be queued`);
  if (ownerIsGone()) throw sessionReplaced();
  const change = {
    id: replaces ?? `${Date.now()}.${Math.random()}`,
    owner,
    kind,
    eventId,
    itemId,
    body,
    name,
    savedAt: Date.now(),
    sent: false,
    refused: null,
  };
  const stored = replaces ? readAll().map((c) => (c.id === replaces ? change : c)) : [...readAll(), change];
  if (PREVIEW || owner === null || !writeAll(stored)) {
    // It cannot be kept. Sent now, it would arrive before the older ones that still wait.
    if (unsent().length > 0) throw new ApiError(0, 'server', null);
    return { sent: true, data: await send(change) };
  }
  if (replaces) stopWaiting(replaces);
  // `data` is null when another tab sent it: the page reads the result itself.
  const outcome = new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      stopWaiting(change.id);
      notify();
    }, timing.waitMs);
    waiters.set(change.id, { resolve, reject, timer });
  });
  flush();
  return outcome;
}

// A sign-up change. It takes the place of an older one for the event that was never sent. One that may have arrived
// stays, and this one goes after it.
export async function submitParticipation({ eventId, name, signedUp, body }) {
  const older = unsent().filter((c) => c.eventId === eventId && isParticipation(c)).at(-1);
  const replaces = older && !older.sent ? older : null;
  const wanted = replaces ? { ...wantedParticipation(replaces), ...body } : body;
  const isSignup = replaces ? replaces.kind === 'signup' : !signedUp && !older;
  if (replaces && isSignup && wanted.intent === 'not_going') {
    remove(replaces.id);
    stopWaiting(replaces.id);
    notify();
    return { sent: false, dropped: true };
  }
  const kind = isSignup ? 'signup' : 'participation';
  const details = { eventId, name, body: isSignup ? { invites: wanted.invites ?? 0 } : wanted };
  return submit(kind, details, replaces?.id);
}

export function dismiss(id) {
  remove(id);
  notify();
}

// Signing out: nothing of this account stays.
export function discardAll() {
  writeAll(readAll().filter((c) => c.owner !== owner));
  stopAllWaiting();
  notify();
}

// As old as saved data may be. Whose it is does not matter: nobody came back for it.
export function eraseOldChanges(now = Date.now()) {
  if (localStorage.getItem(KEY) === null) return;
  // Written back even when nothing is old: readAll() leaves out what it does not know, and that must go too.
  writeAll(readAll().filter((c) => Math.abs(now - c.savedAt) < SAVED_MAX_AGE_MS)); // the clock can be set back
}

// ---- Sending ----

// One tab sends at a time, so a change is sent once. Without locks (an old browser) each tab sends on its own, and
// the server's own rules refuse the second one.
let last = Promise.resolve();
function oneTabAtATime(work) {
  const locks = globalThis.navigator?.locks;
  if (locks) return locks.request(KEY, work);
  last = last.then(work, work);
  return last;
}

let flushes = 0;

export async function flush() {
  flushes += 1;
  try {
    await oneTabAtATime(async () => {
      if (!(await sendAll())) stopAllWaiting();
    });
  } finally {
    flushes -= 1;
    settle();
    notify();
  }
}

// Another tab may have sent or refused a change this page is waiting for.
function settle() {
  if (ownerIsGone()) return stopAllWaiting(); // signed out elsewhere: the changes were erased, not sent
  const changes = readAll();
  for (const id of [...waiters.keys()]) {
    const change = changes.find((c) => c.id === id);
    if (!change) release(id, (waiter) => waiter.resolve({ sent: true, data: null }));
    else if (change.refused) stopWaiting(id);
  }
}

// Sends the changes one after the other. Returns false when it has to stop with some left.
async function sendAll() {
  while (unsent().length > 0) {
    try {
      await wakeServer();
    } catch {
      return false;
    }
    if (!ownerIsHere()) return false;
    const [change] = unsent(); // read after the wait: it can be replaced or removed until now
    if (change && !(await sendOne(change))) return false;
  }
  return true;
}

// Returns false when there was no answer, so the change stays first in the queue.
async function sendOne(change) {
  patch(change.id, { sent: true });
  try {
    const data = await send(change);
    remove(change.id);
    release(change.id, (waiter) => waiter.resolve({ sent: true, data }));
  } catch (err) {
    if (NO_ANSWER.includes(err.kind)) return false;
    const worked = await workedBefore(change, err);
    if (worked === null) return false;
    if (worked) {
      remove(change.id);
      release(change.id, (waiter) => waiter.resolve({ sent: true, data: null }));
    } else refuse(change, err);
  }
  notify();
  return !unsent().some((c) => c.id === change.id); // storage refused the update: stop, or it is sent forever
}

// The page that is still waiting shows the refusal itself. Otherwise it is kept, for the strip.
function refuse(change, err) {
  if (waiters.has(change.id)) {
    remove(change.id);
    release(change.id, (waiter) => waiter.reject(err));
    return;
  }
  const refused = { status: err.status, kind: err.kind, code: err.code, duplicate: Boolean(err.body?.song_id) };
  if (!patch(change.id, { refused })) remove(change.id);
}

// A 404 or 409 on a resend can mean that the first try arrived and only its answer was lost. True or false, or null
// when the current state cannot be read now.
async function workedBefore(change, err) {
  if (!change.sent || ![404, 409].includes(err.status)) return false;
  try {
    const worked = await KINDS[change.kind].worked(change, err);
    return ownerIsGone() ? null : worked; // the answer may be about the account that just signed in
  } catch (readError) {
    return ownerIsGone() || NO_ANSWER.includes(readError.kind) ? null : false;
  }
}

// ---- When it is sent ----

function sendWaiting() {
  if (flushes === 0 && unsent().length > 0) flush();
}

function onVisible() {
  if (document.visibilityState === 'visible') sendWaiting();
}

function onStorage(event) {
  if (event.key !== KEY) return;
  settle();
  notify();
}

let timer = null;

// Starts sending: now, when the connection returns, when the tab becomes visible, and at
// each interval while something waits.
export function startOutbox(overrides = {}) {
  timing = { ...timing, ...overrides };
  if (PREVIEW) return;
  window.addEventListener('online', sendWaiting);
  window.addEventListener('storage', onStorage);
  document.addEventListener('visibilitychange', onVisible);
  timer = setInterval(sendWaiting, timing.retryMs);
  sendWaiting();
}

// Tests only: a page stops with its tab.
export function stopOutbox() {
  window.removeEventListener('online', sendWaiting);
  window.removeEventListener('storage', onStorage);
  document.removeEventListener('visibilitychange', onVisible);
  clearInterval(timer);
}
