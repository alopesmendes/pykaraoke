// Browser run of the saved data and the wake-up check (#92), in headless Chrome, against a mock API that sleeps.
//
//   npm run e2e                    (from frontend/)
//   CHROME_PATH=/path/to/chrome npm run e2e
//
// Not part of `npm test`: it needs Chrome. While the mock sleeps, /health/ hangs, as Render holds the request that
// wakes a service. Any other call in that time is an error: it would get a 429 from Render.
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

// ---------- the mock: a server that is awake, asleep or down ----------
const EVENT = 'e1';
const iso = (days) => new Date(Date.now() + days * 86_400_000).toISOString();
const state = { server: 'awake', held: [], log: [], early: [], refuse: null, renew: null, data: null };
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
    '/health/': { status: 'ok' },
    '/api/me/': me,
    '/api/events/': [event],
    '/api/me/participations/': [{ ...event, ...participation }],
    [`/api/events/${EVENT}/`]: event,
    [`/api/events/${EVENT}/participation/`]: participation,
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

  listeners.push((msg) => {
    if (msg.sessionId !== sessionId) return;
    if (msg.method === 'Runtime.exceptionThrown') pageErrors.push(msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text);
    if (msg.method !== 'Fetch.requestPaused') return;
    const { requestId, request } = msg.params;
    const path = new URL(request.url).pathname;
    if (request.method !== 'OPTIONS') state.log.push(`${request.method} ${path}`);
    if (state.renew && path === '/api/token/refresh/' && request.method === 'POST') {
      state.renew.push(requestId); // the renewal stays on its way until the test answers it
    } else if (state.renew && path.startsWith('/api/') && request.headers.Authorization === 'Bearer a') {
      fulfil(requestId, 401, {});
    } else if (state.server === 'down') {
      cdp('Fetch.failRequest', { requestId, errorReason: 'ConnectionRefused' }).catch(() => {});
    } else if (state.server === 'asleep' && path === '/health/') {
      state.held.push(requestId);
    } else if (state.server === 'asleep') {
      state.early.push(path);
      fulfil(requestId, 429, null);
    } else {
      fulfil(requestId, request.method === 'OPTIONS' ? 200 : route(path)[0], route(path)[1]);
    }
  });

  await cdp('Page.enable');
  await cdp('Runtime.enable');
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
    await cdp('Page.navigate', { url: `${ORIGIN}/${path}` });
    // The same address may open again: wait for the new document, not the one that is leaving.
    await until(() => evaluate(`!window.previousPage && document.readyState === 'complete'`));
  };
  const text = (selector) => evaluate(`document.querySelector('${selector}')?.textContent.replace(/\\s+/g, ' ').trim() ?? null`);
  const has = (selector) => evaluate(`!!document.querySelector('${selector}')`);
  const shows = (selector, words, timeout) => until(async () => (await text(selector))?.includes(words), timeout);
  const click = (selector) => evaluate(`document.querySelector('${selector}').click()`);
  // The server's last answer is an hour old, so the page has to check that it is awake.
  const fallAsleep = async () => {
    await evaluate(`localStorage.setItem('pykaraoke.lastAnswer', String(Date.now() - 3600000))`);
    state.server = 'asleep';
    state.held = [];
    state.early = [];
    state.log = [];
  };
  const wakeUp = () => {
    state.server = 'awake';
    for (const id of state.held.splice(0)) fulfil(id, 200, { status: 'ok' });
  };
  const signIn = () => evaluate(`localStorage.setItem('pykaraoke.tokens', JSON.stringify({ access: 'a', refresh: 'r' }))`);

  // 1. A visitor: the entry page and the sign-in page wake the server at once.
  await go('404.html');
  await evaluate('localStorage.clear()');
  await fallAsleep();
  await go('sign-in.html');
  check('sign-in page: wakes the server as soon as it opens', await until(async () => state.log.includes('GET /health/')), state.log.join(', '));
  check('sign-in page: says the server is waking up', await shows('.waking-notice', 'Le serveur se réveille'));
  wakeUp();
  check('sign-in page: the line goes when the server answers', await until(() => evaluate(`document.querySelector('.waking-notice').hidden`)));
  await fallAsleep();
  // index.html moves on at once, so its own call is told apart by blocking the next page's scripts.
  await cdp('Network.enable');
  await cdp('Network.setBlockedURLs', { urls: ['*/js/pages/sign-in.js'] });
  await go('index.html');
  check('index.html: wakes the server as soon as it opens', await until(async () => state.log.includes('GET /health/')), state.log.join(', '));
  await cdp('Network.setBlockedURLs', { urls: [] });
  wakeUp();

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
    check(`${name}: only /health/ is called, once`, state.early.length === 0 && state.log.length === 1, state.log.join(', '));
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
  fulfil(state.renew[0], 200, { access: 'b', refresh: 'r2' });
  check('click during a renewal: then opens the event', await until(async () => (await evaluate('location.pathname')) === '/event.html'));
  check('click during a renewal: the new tokens are kept', (await evaluate(`localStorage.getItem('pykaraoke.tokens')`)).includes('r2'));
  state.renew = null;

  // 9. Admin pages wait for the live profile, whatever is saved.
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

  // 10. What is kept in the browser, and when it goes.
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

  // 11. Japanese.
  await evaluate(`localStorage.setItem('pykaraoke.lang', 'ja')`);
  await signIn();
  await go('events.html');
  await shows('#list', 'Soirée Jazz');
  await fallAsleep();
  await go('events.html');
  check('Japanese: the date line is translated', await shows('.saved-notice', '時点のデータです', 3000), await text('.saved-notice'));
  wakeUp();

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
