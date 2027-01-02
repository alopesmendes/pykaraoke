// Browser run of the saved data and the request that wakes the server (#92, #100), and of the changes made meanwhile
// (#93), in headless Chrome, against a mock API that sleeps.
//
//   npm run e2e                    (from frontend/)
//   CHROME_PATH=/path/to/chrome npm run e2e
//
// Not part of `npm test`: it needs Chrome. While the mock sleeps, the first request hangs, as Render holds the one
// that wakes a service. Any other call in that time is an error: it would get a 429 from Render. /health/ is always
// refused, as some content blockers do (#100).
//
// What it proves that the node tests cannot: the real pages show saved data while the server sleeps, then the live
// data, and the update disturbs neither an unsaved choice nor a playing song.

import { spawn } from 'node:child_process';
import { access, mkdtemp, readFile, rm } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, extname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const FRONTEND = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const API_ORIGIN = 'http://localhost:8000';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const CHROME_CANDIDATES = [
  process.env.CHROME_PATH,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/google-chrome-stable',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
].filter(Boolean);

async function findChrome() {
  for (const path of CHROME_CANDIDATES) {
    try {
      await access(path);
      return path;
    } catch {
      // try the next one
    }
  }
  console.error('No Chrome found. Set CHROME_PATH to a Chrome or Chromium binary.');
  process.exit(2);
}

// ---------- a static server for the frontend, on a free port ----------
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml' };
const server = createServer(async (req, res) => {
  const path = new URL(req.url, 'http://localhost').pathname;
  try {
    const body = await readFile(join(FRONTEND, path === '/' ? 'index.html' : path));
    res.writeHead(200, { 'Content-Type': TYPES[extname(path)] ?? 'application/octet-stream' });
    res.end(body);
  } catch {
    res.writeHead(404).end('not found');
  }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const ORIGIN = `http://localhost:${server.address().port}`;

// Access tokens as the API makes them: the account's permanent id is their `sub`.
const accessToken = (n) => `h.${Buffer.from(JSON.stringify({ sub: 'marie-id', n })).toString('base64url')}.s`;
const FIRST_TOKEN = accessToken(1);

// ---------- the mock: a server that is awake, asleep, starting (no answer yet) or down ----------
const EVENT = 'e1';
const iso = (days) => new Date(Date.now() + days * 86_400_000).toISOString();
const state = { server: 'awake', held: [], log: [], early: [], health: 0, refuse: null, renew: null, data: null, answers: {} };
const freshData = () => ({
  me: { pseudo: 'marie', fullname: 'Marie Curie', is_staff: false, is_verified: true, role: 'participant' },
  event: { id: EVENT, title: 'Soirée Jazz', place: 'Chez Marie', starts_at: iso(9), signup_deadline: iso(5), duration_minutes: 180, capacity: 12, seats_taken: 4 },
  participation: { intent: 'going', placement: 'waiting', invites: 1 },
  budget: { share_seconds: 900, used_seconds: 200, remaining_share_seconds: 700, approx_songs: 3, event_remaining_seconds: 9000 },
  songs: [{ id: 's1', title: 'Take Five', url: 'https://www.youtube.com/watch?v=abc123', owner_pseudo: 'marie', duration_seconds: 200, is_mine: true, co_singers: [] }],
});
state.data = freshData();

function route(path) {
  const { me, event, participation, budget, songs } = state.data;
  const answers = {
    '/api/me/': me,
    '/api/events/': [event],
    '/api/me/participations/': participation ? [{ ...event, ...participation }] : [],
    [`/api/events/${EVENT}/`]: event,
    ...(participation && { [`/api/events/${EVENT}/participation/`]: participation }),
    [`/api/events/${EVENT}/playlist/`]: { count: songs.length, page: 1, page_size: 20, results: songs },
    [`/api/events/${EVENT}/playlist/budget/`]: budget,
    [`/api/events/${EVENT}/playlist/duet-requests/`]: [],
    '/api/admin/events/': [],
  };
  return path in answers && path !== state.refuse ? [200, answers[path]] : [404, { detail: `no mock for ${path}` }];
}

// ---------- Chrome, over a pipe ----------
const profile = await mkdtemp(join(tmpdir(), 'pykaraoke-e2e-'));
const chrome = spawn(await findChrome(), [
  '--headless=new', '--remote-debugging-pipe', `--user-data-dir=${profile}`,
  '--no-first-run', '--disable-gpu', '--no-sandbox', 'about:blank',
], { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] });

let nextId = 1;
let buffer = '';
const waiting = new Map();
const listeners = [];
chrome.stdio[4].on('data', (chunk) => {
  buffer += chunk.toString('utf8');
  for (let cut = buffer.indexOf('\0'); cut >= 0; cut = buffer.indexOf('\0')) {
    const msg = JSON.parse(buffer.slice(0, cut));
    buffer = buffer.slice(cut + 1);
    if (msg.id && waiting.has(msg.id)) {
      const { ok, fail } = waiting.get(msg.id);
      waiting.delete(msg.id);
      if (msg.error) fail(new Error(JSON.stringify(msg.error)));
      else ok(msg.result);
    } else {
      listeners.forEach((fn) => fn(msg));
    }
  }
});
const send = (method, params = {}, sessionId) => new Promise((ok, fail) => {
  const id = nextId++;
  waiting.set(id, { ok, fail });
  chrome.stdio[3].write(`${JSON.stringify({ id, method, params, ...(sessionId && { sessionId }) })}\0`);
});

const results = [];
const pageErrors = [];
const check = (name, pass, extra = '') => {
  results.push({ name, pass });
  console.log(`${pass ? 'PASS' : 'FAIL'}  ${name}${extra ? `  [${extra}]` : ''}`);
};

try {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const cdp = (method, params) => send(method, params, sessionId);

  const evaluate = async (expression) => {
    const r = await cdp('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(`page error: ${r.exceptionDetails.exception?.description ?? r.exceptionDetails.text}`);
    return r.result.value;
  };

  // A change: applied to the data, unless the test set another answer for it in state.answers.
  const write = (method, path, body) => {
    const line = `${method} ${path}`;
    state.log[state.log.length - 1] = `${line} ${JSON.stringify(body)}`;
    if (state.answers[line]) return state.answers[line];
    if (path.endsWith('/participation/')) {
      state.data.participation = { intent: 'going', placement: 'waiting', invites: 0, ...state.data.participation, ...body };
      return [method === 'POST' ? 201 : 200, state.data.participation];
    }
    if (method === 'DELETE') state.data.songs = state.data.songs.filter((song) => !path.includes(`/${song.id}/`));
    return [method === 'DELETE' ? 200 : 201, {}];
  };
  const fulfil = (requestId, code, body) => cdp('Fetch.fulfillRequest', {
    requestId,
    responseCode: code,
    responseHeaders: [
      { name: 'Access-Control-Allow-Origin', value: ORIGIN },
      { name: 'Access-Control-Allow-Headers', value: 'authorization, content-type, accept' },
      { name: 'Access-Control-Allow-Methods', value: 'GET, POST, PATCH, DELETE, OPTIONS' },
      { name: 'Content-Type', value: 'application/json' },
    ],
    body: Buffer.from(JSON.stringify(body)).toString('base64'),
  }).catch(() => {}); // the page that asked may be gone

  // The answer of a server that is awake.
  const answer = (requestId, request) => {
    const path = new URL(request.url).pathname;
    if (['GET', 'OPTIONS'].includes(request.method)) {
      const [code, body] = route(path);
      fulfil(requestId, request.method === 'OPTIONS' ? 200 : code, body);
    } else if (request.method === 'POST' && path === '/sign-in/') {
      fulfil(requestId, 200, { access_token: FIRST_TOKEN, refresh_token: 'r' });
    } else {
      const [code, body] = write(request.method, path, request.postData ? JSON.parse(request.postData) : null);
      fulfil(requestId, code, body);
    }
  };

  listeners.push((msg) => {
    if (msg.sessionId !== sessionId) return;
    if (msg.method === 'Runtime.exceptionThrown') pageErrors.push(msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text);
    if (msg.method !== 'Fetch.requestPaused') return;
    const { requestId, request } = msg.params;
    const path = new URL(request.url).pathname;
    if (path === '/health/') {
      state.health += 1;
      cdp('Fetch.failRequest', { requestId, errorReason: 'BlockedByClient' }).catch(() => {});
      return;
    }
    if (request.method !== 'OPTIONS') state.log.push(`${request.method} ${path}`);
    if (state.renew && path === '/api/token/refresh/' && request.method === 'POST') {
      state.renew.push(requestId); // the renewal stays on its way until the test answers it
    } else if (state.renew && path.startsWith('/api/') && request.headers.Authorization === `Bearer ${FIRST_TOKEN}`) {
      fulfil(requestId, 401, {});
    } else if (state.server === 'down' || (state.server === 'starting' && request.method !== 'OPTIONS')) {
      cdp('Fetch.failRequest', { requestId, errorReason: 'ConnectionRefused' }).catch(() => {});
    } else if (state.server === 'asleep' && state.held.length === 0 && request.method !== 'OPTIONS') {
      state.held.push({ requestId, request });
    } else if (state.server === 'asleep' && request.method !== 'OPTIONS') {
      state.early.push(path);
      fulfil(requestId, 429, null);
    } else {
      answer(requestId, request);
    }
  });

  await cdp('Page.enable');
  await cdp('Runtime.enable');
  await cdp('Network.enable'); // setBlockedURLs needs it
  await cdp('Fetch.enable', { patterns: [{ urlPattern: `${API_ORIGIN}/*` }] });
  await cdp('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });

  const until = async (fn, timeout = 8000) => {
    const started = Date.now();
    while (Date.now() - started < timeout) {
      if (await fn().catch(() => false)) return true; // the page may be between two documents
      await sleep(100);
    }
    return false;
  };
  const go = async (path) => {
    await evaluate('window.previousPage = true');
    state.held = []; // the page that asked is gone
    await cdp('Page.navigate', { url: `${ORIGIN}/${path}` });
    // The same address may open again: wait for the new document, not the one that is leaving.
    await until(() => evaluate(`!window.previousPage && document.readyState === 'complete'`));
  };
  const text = (selector) => evaluate(`document.querySelector('${selector}')?.textContent.replace(/\\s+/g, ' ').trim() ?? null`);
  const has = (selector) => evaluate(`!!document.querySelector('${selector}')`);
  const shows = (selector, words, timeout) => until(async () => (await text(selector))?.includes(words), timeout);
  const click = (selector) => evaluate(`document.querySelector('${selector}').click()`);
  // The server's last answer is an hour old, so one request has to go first.
  const fallAsleep = async () => {
    await evaluate(`localStorage.setItem('pykaraoke.lastAnswer', String(Date.now() - 3600000))`);
    state.server = 'asleep';
    state.held = [];
    state.early = [];
    state.log = [];
  };
  const wakeUp = () => {
    state.server = 'awake';
    for (const { requestId, request } of state.held.splice(0)) answer(requestId, request);
  };
  const signIn = () => evaluate(`localStorage.setItem('pykaraoke.tokens', JSON.stringify({ access: '${FIRST_TOKEN}', refresh: 'r' }))`);

  // 1. A visitor: opening a page sends nothing. The sign-in itself wakes the server.
  await go('404.html');
  await evaluate('localStorage.clear()');
  await fallAsleep();
  await go('index.html');
  await until(async () => (await evaluate('location.pathname')) === '/sign-in.html');
  await until(() => has('.page-tools button'));
  await sleep(500);
  check('sign-in.html and index.html send nothing to wake the server', state.log.length === 0 && state.health === 0, state.log.join(', '));
  const fillAndSubmit = () => evaluate(`document.getElementById('pseudo').value = 'marie';
    document.getElementById('password').value = 'secret-123'; document.getElementById('signin-form').requestSubmit()`);
  const SIGN_IN_KEPT = `document.getElementById('pseudo').value === 'marie' && document.getElementById('password').value === 'secret-123' && document.getElementById('error').hidden`;
  await fillAndSubmit();
  const noticed = await shows('.waking-notice', 'Le serveur se réveille');
  const kept = await evaluate(SIGN_IN_KEPT);
  const sentOnce = state.log.join() === 'POST /sign-in/' && state.early.length === 0;
  wakeUp();
  const signedIn = await until(async () => (await evaluate('location.pathname')) === '/events.html');
  check('a sign-in to a sleeping server shows the waking notice, keeps the form filled and succeeds', noticed && kept && sentOnce && signedIn, `notice ${noticed}, kept ${kept}, once ${sentOnce}, signed in ${signedIn}`);

  // The server starts, and its first answers never reach the page: the sign-in goes again by itself.
  await go('404.html');
  await evaluate('localStorage.clear()');
  await fallAsleep();
  state.server = 'starting';
  await go('sign-in.html');
  await until(() => has('.page-tools button'));
  await fillAndSubmit();
  await until(async () => state.log.length === 1);
  await sleep(300);
  const stillKept = await evaluate(SIGN_IN_KEPT);
  state.server = 'awake';
  const signedInLater = await until(async () => (await evaluate('location.pathname')) === '/events.html');
  check('a sign-in that fails while the server starts is sent again, with the form still filled', stillKept && signedInLater, `kept ${stillKept}, signed in ${signedInLater}`);
  await go('404.html');
  await evaluate('localStorage.clear()');

  // Every signed-in page, with /health/ refused and no recent answer: the page calls the API and stays (#100).
  const SIGNED_IN_PAGES = [
    'events.html', 'history.html', `event.html?id=${EVENT}`, `playlist.html?id=${EVENT}`, 'verify.html',
    'admin/events.html', `admin/roster.html?id=${EVENT}`, 'admin/participants.html', 'admin/participant.html?id=p1',
    'admin/guests.html',
  ];
  for (const page of SIGNED_IN_PAGES) {
    state.data = freshData();
    state.data.me = { ...state.data.me, is_staff: true, role: 'admin', is_verified: page !== 'verify.html' };
    await go('404.html');
    await evaluate('localStorage.clear()');
    await signIn();
    state.log = [];
    await go(page);
    const called = await until(async () => state.log.includes('GET /api/me/'), 3000);
    await sleep(300);
    const stays = (await evaluate('location.pathname')) === `/${page.split('?')[0]}`;
    check(`${page.split('?')[0]}: opens when /health/ is refused`, called && stays, state.log.join(', '));
  }
  state.data = freshData();
  await go('404.html');
  await evaluate('localStorage.clear()');

  // 2. A first visit with nothing saved waits for the server, then shows the page.
  await signIn();
  await fallAsleep();
  await go('events.html');
  await sleep(500);
  check('nothing saved: the page waits and does not leave', (await evaluate('location.pathname')) === '/events.html' && !(await has('.site-header')));
  wakeUp();
  check('nothing saved: the live data shows when the server wakes', await shows('#list', 'Soirée Jazz'));

  // 3. Each page, once visited, shows its saved data while the server sleeps, then the live data.
  const pages = [
    ['events.html', '#list', 'Soirée Jazz', 'Soirée Rock'],
    ['history.html', '#history', 'Soirée Jazz', 'Soirée Rock'],
    [`event.html?id=${EVENT}`, '#event-title', 'Soirée Jazz', 'Soirée Rock'],
    [`playlist.html?id=${EVENT}`, '#songs', 'Take Five', 'So What'],
  ];
  for (const [page, selector, before, after] of pages) {
    const name = page.split('?')[0];
    state.data = freshData();
    await go(page);
    await shows(selector, before);
    await sleep(300);
    await fallAsleep();
    await go(page);
    check(`${name}: saved data shows while the server sleeps`, await shows(selector, before, 3000), await text(selector));
    check(`${name}: the header shows from the saved profile`, await shows('.site-header', '@marie', 3000));
    check(`${name}: the saved data is dated`, await shows('.saved-notice', 'Données du', 3000), await text('.saved-notice'));
    check(`${name}: no sideways scroll at 390px`, await evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth'));
    check(`${name}: only one request is sent`, state.early.length === 0 && state.log.length === 1, state.log.join(', '));
    state.data.event.title = 'Soirée Rock';
    state.data.songs[0].title = 'So What';
    wakeUp();
    check(`${name}: the live data replaces it`, await shows(selector, after), await text(selector));
    check(`${name}: the date line goes`, await until(async () => !(await has('.saved-notice'))));
  }

  // 4. An awake server: the saved data never flashes its date line.
  await go('events.html');
  const flashed = await until(() => has('.saved-notice'), 1500);
  check('awake server: no date line', !flashed);

  // 5. The live load fails: the saved data stays, with a way to try again.
  state.server = 'down';
  await go('events.html');
  check('server down: says the update is not possible', await shows('.saved-notice', 'Mise à jour impossible', 15_000), await text('.saved-notice'));
  check('server down: the saved data and the header stay', (await text('#list')).includes('Soirée Rock') && (await has('.site-header')) && !(await has('.outage-panel')));
  state.server = 'awake';
  state.data.event.title = 'Soirée Soul';
  await click('.saved-notice button');
  check('server back: the retry button brings the live data', await shows('#list', 'Soirée Soul'));
  check('server back: the date line goes', await until(async () => !(await has('.saved-notice'))));

  // 6. An update does not undo a choice that is not saved yet.
  state.data = freshData();
  await go(`event.html?id=${EVENT}`);
  await shows('#event-title', 'Soirée Jazz');
  await sleep(300);
  await fallAsleep();
  await go(`event.html?id=${EVENT}`);
  await shows('#guest-count', '1', 3000);
  await click('#guest-plus');
  await click('#intent');
  state.data.event.title = 'Soirée Rock';
  state.data.participation.placement = 'accepted';
  wakeUp();
  await shows('#event-title', 'Soirée Rock');
  await sleep(300);
  check('unsaved choice: the guest count stays', (await text('#guest-count')) === '2', await text('#guest-count'));
  check('unsaved choice: the switch stays', await evaluate(`document.getElementById('intent').getAttribute('aria-checked') === 'false'`));
  check('unsaved choice: the placement is still updated', await shows('#placement', 'Accept'), await text('#placement'));

  // 7. An update that changes no song leaves a playing song alone. The video itself is not loaded here.
  await cdp('Network.setBlockedURLs', { urls: ['*://www.youtube.com/*'] });
  state.data = freshData();
  await go(`playlist.html?id=${EVENT}`);
  await shows('#songs', 'Take Five');
  await sleep(300);
  for (const [name, change, kept] of [
    ['nothing changed', () => {}, true],
    ['only the budget changed', () => { state.data.budget.event_remaining_seconds = 60; }, true],
    ['the songs changed', () => { state.data.songs[0].title = 'So What'; }, false],
  ]) {
    await fallAsleep();
    await go(`playlist.html?id=${EVENT}`);
    await shows('#songs', 'Take Five', 3000);
    await evaluate(`window.row = document.querySelector('.song-row'); document.querySelector('.song-row__tile').click()`);
    const opened = await until(() => evaluate(`!document.querySelector('.song-row__player').hidden`), 1000);
    change();
    wakeUp();
    await until(async () => state.log.some((line) => line.endsWith('/duet-requests/')));
    await sleep(500);
    check(`playing song, ${name}: the row is ${kept ? 'left alone' : 'drawn again'}`, opened && (await evaluate('window.row.isConnected')) === kept);
  }
  await cdp('Network.setBlockedURLs', { urls: [] });

  // 8. A click on a saved card while the session is renewed waits for the new tokens: the old ones work once.
  state.data = freshData();
  await go('events.html');
  await shows('#list', 'Soirée Jazz');
  await sleep(300);
  state.renew = [];
  await go('events.html');
  await until(async () => state.renew.length === 1);
  await click('.event-card');
  await sleep(400);
  check('click during a renewal: the page waits', (await evaluate('location.pathname')) === '/events.html');
  fulfil(state.renew[0], 200, { access: accessToken(2), refresh: 'r2' });
  check('click during a renewal: then opens the event', await until(async () => (await evaluate('location.pathname')) === '/event.html'));
  check('click during a renewal: the new tokens are kept', (await evaluate(`localStorage.getItem('pykaraoke.tokens')`)).includes('r2'));
  state.renew = null;

  // 9. An awake server: a sign-up looks as it always did.
  const changes = () => state.log.filter((line) => !/^(GET|POST \/api\/token)/.test(line));
  const SIGN_UP = `/api/events/${EVENT}/participation/`;
  const WAITING = "En attente d'envoi";
  const visible = (selector) => evaluate(`(() => { const n = document.querySelector('${selector}'); return !!n && n.getClientRects().length > 0; })()`);
  state.data = freshData();
  state.data.participation = null;
  await go(`event.html?id=${EVENT}`);
  await until(() => visible('#signup'));
  state.log = [];
  await click('#signup');
  check('awake server: the sign-up shows its placement', await shows('#placement', 'En attente') && (await text('#placement')) !== WAITING, await text('#placement'));
  await sleep(300);
  check('awake server: no strip, one request', !(await visible('.outbox-strip')) && changes().length === 1, changes().join(' | '));

  // 10. A sign-up while the server sleeps: kept, changed, reloaded, then sent once.
  state.data = freshData();
  state.data.participation = null;
  await go('events.html');
  await shows('#list', 'Soirée Jazz');
  await go(`event.html?id=${EVENT}`);
  await until(() => visible('#signup'));
  await sleep(300);
  await fallAsleep();
  await go(`event.html?id=${EVENT}`);
  check('asleep: a person who is not signed up gets the sign-up button', await until(() => visible('#signup'), 3000));
  await click('#signup');
  await sleep(1500);
  check('asleep: nothing is shown as waiting before 4 seconds', !(await visible('.outbox-strip')));
  check('asleep: then the sign-up waits to be sent', await shows('#placement', WAITING, 5000), await text('#placement'));
  check('asleep: the strip counts it', await shows('.outbox-strip', '1 changement en attente'), await text('.outbox-strip'));
  check('asleep: it is never shown as accepted or placed', (await text('#participation-section .panel__head')).endsWith(WAITING) && !(await visible('#playlist-link')));
  await click('#guest-plus');
  await click('#save');
  await sleep(4300);
  check('asleep: the page stays usable, and it is still one change', await shows('.outbox-strip', '1 changement') && (await text('#guest-count')) === '1', await text('.outbox-strip'));
  check('asleep: the list does not show a placement either', await (async () => {
    await go('events.html');
    return (await shows('#list', 'Non inscrit', 3000)) && (await shows('.outbox-strip', '1 changement', 3000));
  })(), await text('#list'));
  await cdp('Emulation.setDeviceMetricsOverride', { width: 320, height: 844, deviceScaleFactor: 1, mobile: true });
  check('strip: no sideways scroll at 320px', await evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth'));
  await cdp('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await go(`event.html?id=${EVENT}`);
  check('reload: the change is still there', await shows('#placement', WAITING, 3000) && (await text('#guest-count')) === '1');
  check('asleep: no change was sent to a sleeping server', state.early.length === 0 && changes().length === 0, changes().join(' | '));
  wakeUp();
  check('waiting changes are sent when the server is back', await until(async () => changes().length === 1), changes().join(' | '));
  check('server back: the strip goes', await until(async () => !(await visible('.outbox-strip'))));
  check('server back: the placement is the one of the server', await until(async () => (await text('#placement')) === 'En attente'), await text('#placement'));
  await sleep(500);
  check('server back: exactly one sign-up arrived', changes().length === 1 && changes()[0] === `POST ${SIGN_UP} {"invites":1}`, changes().join(' | '));

  // 11. Songs: what waits is on the list, and a late refusal stays with its reason.
  state.data = freshData();
  await cdp('Network.setBlockedURLs', { urls: ['*://www.youtube.com/*'] });
  await go(`playlist.html?id=${EVENT}`);
  await shows('#songs', 'Take Five');
  await sleep(300);
  await fallAsleep();
  await go(`playlist.html?id=${EVENT}`);
  await shows('#songs', 'Take Five', 3000);
  await evaluate(`document.getElementById('add-open').click();
    document.getElementById('url').value = 'https://youtu.be/abc';
    document.getElementById('title').value = 'Blue in Green';
    document.getElementById('add-form').requestSubmit()`);
  await evaluate(`document.querySelector('.song-row__actions .button--danger-text').click(); document.querySelector('#delete-dialog [value=confirm]').click()`);
  check('song added: on the list, waiting', await until(async () => (await text('#songs .song-row:last-child')) === `Blue in Green${WAITING}`, 6000), await text('#songs'));
  check('song deleted: marked as waiting, with no more actions', await until(async () => (await text('#songs .song-row')).includes(WAITING) && !(await has('.song-row__actions button')), 6000), await text('#songs'));
  check('two changes: the strip counts them', await shows('.outbox-strip', '2 changements'), await text('.outbox-strip'));
  state.answers[`POST /api/events/${EVENT}/playlist/`] = [403, { detail: 'no' }];
  wakeUp();
  check('late refusal: kept in the strip with its reason', await shows('.outbox-strip', 'Ajout de « Blue in Green » : refusé. Seuls les participants acceptés'), await text('.outbox-strip'));
  check('the change after it is still sent, in order', await until(async () => changes().length === 2) && changes()[0].startsWith('POST') && changes()[1].startsWith('DELETE'), changes().join(' | '));
  check('the list is the one of the server', await until(async () => !(await has('#songs .song-row'))), await text('#songs'));
  await go('events.html');
  check('another page still shows the refusal', await shows('.outbox-strip', 'Blue in Green'));
  await click('.outbox-strip li button');
  check('dismissed: the strip goes', !(await visible('.outbox-strip')) && (await evaluate(`localStorage.getItem('pykaraoke.outbox')`)) === null);
  state.answers = {};
  await cdp('Network.setBlockedURLs', { urls: [] });

  // 12. Signing out with a change that is not sent.
  state.data = freshData();
  await go(`event.html?id=${EVENT}`);
  await shows('#event-title', 'Soirée Jazz');
  await sleep(300);
  await fallAsleep();
  await go(`event.html?id=${EVENT}`);
  await until(() => visible('#save'), 3000);
  await click('#guest-plus');
  await click('#save');
  await shows('.outbox-strip', '1 changement', 6000);
  await click('.account__item');
  const LAST_DIALOG = 'body > dialog[open]';
  check('sign-out: asks first', await shows(LAST_DIALOG, 'il sera perdu'), await text(LAST_DIALOG));
  await click(`${LAST_DIALOG} [value=stay]`);
  await sleep(200);
  check('sign-out: staying keeps the session and the change', (await evaluate('location.pathname')) === '/event.html' && (await visible('.outbox-strip')) && !(await has(LAST_DIALOG)));
  await click('.account__item');
  await shows(LAST_DIALOG, 'il sera perdu');
  await click(`${LAST_DIALOG} [value=confirm]`);
  check('sign-out: confirming signs out', await until(async () => (await evaluate('location.pathname')) === '/sign-in.html'));
  check('sign-out: the change is erased', (await evaluate(`localStorage.getItem('pykaraoke.outbox')`)) === null);
  wakeUp();
  await sleep(500);
  check('sign-out: nothing was sent', changes().length === 0, changes().join(' | '));
  await signIn();

  // 13. Another account signs in while a page of the first one is open with a change that waits.
  state.data = freshData();
  await go(`event.html?id=${EVENT}`);
  await shows('#event-title', 'Soirée Jazz');
  await sleep(300);
  await fallAsleep();
  await go(`event.html?id=${EVENT}`);
  await until(() => visible('#save'), 3000);
  await click('#guest-plus');
  await click('#save');
  await shows('.outbox-strip', '1 changement', 6000);
  const bob = `h.${Buffer.from(JSON.stringify({ sub: 'bob-id' })).toString('base64url')}.s`;
  await evaluate(`localStorage.setItem('pykaraoke.session', 'bob'); localStorage.setItem('pykaraoke.tokens', JSON.stringify({ access: '${bob}', refresh: 'rb' }));
    Object.keys(localStorage).filter((k) => k.startsWith('pykaraoke.saved:')).forEach((k) => localStorage.removeItem(k)); window.previousPage = true`);
  state.data.me.pseudo = 'bob';
  wakeUp();
  check('other account: the page opens again for that account', await until(() => evaluate('!window.previousPage')) && (await shows('.site-header', '@bob')));
  await sleep(500);
  check('other account: it does not see or send the change', changes().length === 0 && !(await visible('.outbox-strip')), changes().join(' | '));
  state.data = freshData();
  await evaluate(`localStorage.setItem('pykaraoke.session', 'marie'); localStorage.removeItem('pykaraoke.saved:/api/me/')`);
  await signIn();
  await go('events.html');
  check('first account back: its change is sent, once', await until(async () => changes().length === 1), changes().join(' | '));

  // 14. Admin pages wait for the live profile, whatever is saved.
  state.data = freshData();
  state.data.me = { ...state.data.me, is_staff: true, role: 'admin' };
  await go('events.html');
  await until(() => evaluate(`JSON.parse(localStorage.getItem('pykaraoke.saved:/api/me/')).data.is_staff`));
  await fallAsleep();
  await go('admin/events.html');
  await sleep(700);
  check('admin page: no header while the server sleeps', !(await has('.site-header')));
  wakeUp();
  check('admin page: opens with the live profile', await shows('.site-header', '@marie'));

  // 15. What is kept in the browser, and when it goes.
  const savedKeys = () => evaluate(`Object.keys(localStorage).filter((k) => k.startsWith('pykaraoke.saved:')).join(' ')`);
  check('no admin route is saved', !(await savedKeys()).includes('admin'), await savedKeys());
  check('no full name is saved', !(await evaluate(`JSON.stringify(localStorage).includes('Curie')`)));
  await go(`event.html?id=${EVENT}`);
  await shows('#event-title', 'Soirée Jazz');
  await sleep(300);
  state.refuse = `/api/events/${EVENT}/`;
  await go(`event.html?id=${EVENT}`);
  check('refused event: the message replaces the saved data', await shows('#error', 'Introuvable') && (await text('#event-title')) !== 'Soirée Jazz', await text('#event-title'));
  state.refuse = null;
  await go('events.html');
  await shows('#list', 'Soirée Jazz');
  await click('.account__item');
  await until(async () => (await evaluate('location.pathname')) === '/sign-in.html');
  check('signing out erases the saved data', (await savedKeys()) === '', await savedKeys());

  // 16. Japanese.
  await evaluate(`localStorage.setItem('pykaraoke.lang', 'ja')`);
  await signIn();
  await go('events.html');
  await shows('#list', 'Soirée Jazz');
  await fallAsleep();
  await go('events.html');
  check('Japanese: the date line is translated', await shows('.saved-notice', '時点のデータです', 3000), await text('.saved-notice'));
  wakeUp();

  check('no page ever calls /health/', state.health === 0, String(state.health));
  check('no console error or exception in the whole run', pageErrors.length === 0, pageErrors.join(' | '));
} catch (err) {
  console.error('HARNESS ERROR', err);
  results.push({ name: 'harness', pass: false });
} finally {
  const exited = new Promise((done) => chrome.once('exit', done));
  chrome.kill();
  await Promise.race([exited, sleep(5000)]);
  server.close();
  await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }).catch(() => {});
  const failed = results.filter((r) => !r.pass).length;
  console.log(`\n${results.length - failed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
}
