// Browser run of the unavailable page (#61), in headless Chrome, against a mock API.
//
//   npm run e2e                    (from frontend/)
//   CHROME_PATH=/path/to/chrome npm run e2e
//
// Not part of `npm test`: it needs Chrome. The mock API answers on http://localhost:8000 (the API base for
// any local host), so no backend is needed. Chrome is driven over a pipe with the DevTools protocol.
//
// What it proves that the node tests cannot: the four screens render from the query string, the heading takes
// focus, the layout holds at 320px, the page returns to `next` when the API answers, an unsafe `next` falls back,
// and a real page sends an outage to this screen.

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

// ---------- the mock: the answer to the page's check, and an outage for every other API call ----------
// check: 'ok' or 'down', for the profile asked without a token. outage: null, 'network' (no answer) or 'unavailable' (503).
const state = { check: 'down', outage: null, failPaths: [], log: [] };

function route(method, url, signedIn) {
  const path = new URL(url).pathname;
  state.log.push(`${method} ${path}`);
  if (path === '/api/me/' && !signedIn) return state.check === 'ok' ? [401, { detail: 'no token' }] : [503, { detail: 'down' }];
  if (path === '/api/me/') return [200, { pseudo: 'marie', fullname: 'Marie Curie', is_staff: false, is_verified: true }];
  if (path === '/api/events/' || path === '/api/me/participations/') return [200, []];
  return [404, { detail: `no mock for ${path}` }];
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

  listeners.push((msg) => {
    if (msg.sessionId !== sessionId) return;
    if (msg.method === 'Runtime.exceptionThrown') pageErrors.push(msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text);
    if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') pageErrors.push(msg.params.args.map((a) => a.value ?? a.description).join(' '));
    if (msg.method !== 'Fetch.requestPaused') return;
    const { requestId, request } = msg.params;
    const cors = [
      { name: 'Access-Control-Allow-Origin', value: ORIGIN },
      { name: 'Access-Control-Allow-Headers', value: 'authorization, content-type, accept' },
      { name: 'Access-Control-Allow-Methods', value: 'GET, POST, PATCH, DELETE, OPTIONS' },
    ];
    if (request.method === 'OPTIONS') {
      cdp('Fetch.fulfillRequest', { requestId, responseCode: 204, responseHeaders: cors });
      return;
    }
    const path = new URL(request.url).pathname;
    if (path.startsWith('/api/') && state.outage === 'network') {
      state.log.push(`${request.method} ${path} (no answer)`);
      cdp('Fetch.failRequest', { requestId, errorReason: 'ConnectionRefused' });
      return;
    }
    const [code, body] = (path.startsWith('/api/') && state.outage === 'unavailable') || state.failPaths.includes(path)
      ? [503, { detail: 'down' }]
      : state.forbidden === path
        ? [404, { detail: 'Not found' }]
        : route(request.method, request.url, Boolean(request.headers.Authorization));
    cdp('Fetch.fulfillRequest', {
      requestId,
      responseCode: code,
      responseHeaders: [...cors, { name: 'Content-Type', value: 'application/json' }],
      body: Buffer.from(JSON.stringify(body)).toString('base64'),
    });
  });

  await cdp('Page.enable');
  await cdp('Runtime.enable');
  await cdp('Fetch.enable', { patterns: [{ urlPattern: `${API_ORIGIN}/*` }] });

  // The language is set before each page loads. The server answered just now and nothing is saved, so each page meets
  // the outage itself: offline.e2e.mjs covers the wake-up check and the saved data.
  let languageScript = null;
  const useLanguage = async (lang) => {
    if (languageScript) await cdp('Page.removeScriptToEvaluateOnNewDocument', { identifier: languageScript });
    ({ identifier: languageScript } = await cdp('Page.addScriptToEvaluateOnNewDocument', {
      source: `localStorage.setItem('pykaraoke.lang','${lang}'); localStorage.setItem('pykaraoke.tokens', JSON.stringify({access:'a',refresh:'r'}));
        localStorage.setItem('pykaraoke.lastAnswer', String(Date.now()));
        Object.keys(localStorage).filter((k) => k.startsWith('pykaraoke.saved:')).forEach((k) => localStorage.removeItem(k));`,
    }));
  };
  await useLanguage('fr');

  const go = async (path) => { await cdp('Page.navigate', { url: `${ORIGIN}/${path}` }); await sleep(900); };
  const viewport = (width, height) => cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 600 });
  // Polls until the condition holds, or gives up after the timeout.
  const until = async (fn, timeout = 10_000) => {
    const started = Date.now();
    while (Date.now() - started < timeout) {
      if (await fn()) return true;
      await sleep(200);
    }
    return false;
  };
  const text = (selector) => evaluate(`document.querySelector('${selector}')?.textContent.replace(/\\s+/g, ' ').trim() ?? null`);
  const isHidden = (selector) => evaluate(`document.querySelector('${selector}').hidden`);
  const path = () => evaluate('location.pathname');
  const search = () => evaluate('location.search');
  const click = async (selector) => { await evaluate(`document.querySelector('${selector}').click()`); await sleep(300); };
  const visibleHeading = () => text('[data-reason]:not([hidden]) h1');

  // 1. The four screens, French, 390px wide.
  await viewport(390, 844);

  await go('unavailable.html?reason=waking&next=events.html');
  check('waking: the heading says the server is waking up', (await visibleHeading()) === 'Le serveur se réveille', await visibleHeading());
  check('waking: the body says it can take two minutes', (await text('[data-reason]:not([hidden]) p')).includes("jusqu'à deux minutes"));
  check('waking: no retry button (it waits on its own)', await isHidden('#retry'));
  check('waking: the other three screens are hidden', (await isHidden('[data-reason="down"]')) && (await isHidden('[data-reason="offline"]')) && (await isHidden('[data-reason="error"]')));

  await go('unavailable.html?reason=down&next=events.html');
  check('down: the heading says the service is temporarily unavailable', (await visibleHeading()) === 'Le service est momentanément indisponible', await visibleHeading());
  check('down: nothing was lost is said', (await text('[data-reason]:not([hidden]) p')).includes("Rien n'a été perdu"));
  check('down: the retry button is shown', !(await isHidden('#retry')));
  check('down: the waking screen is hidden', await isHidden('[data-reason="waking"]'));

  await go('unavailable.html?reason=offline&next=events.html');
  check('offline: the heading says there is no connection', (await visibleHeading()) === 'Pas de connexion', await visibleHeading());
  check('offline: the retry button is shown', !(await isHidden('#retry')));

  await go('unavailable.html?reason=error&next=events.html');
  check('error: the heading says an unexpected error happened', (await visibleHeading()) === 'Une erreur inattendue est survenue', await visibleHeading());
  check('error: the code line says Code 500', (await text('#error-code')) === 'Code 500', await text('#error-code'));
  check('error: the home link is shown', !(await isHidden('[data-reason="error"] a')));

  await go('unavailable.html?reason=nonsense&next=events.html');
  check('an unknown reason shows the error screen', (await visibleHeading()) === 'Une erreur inattendue est survenue', await visibleHeading());

  // 2. Focus, roles and words the person should not see.
  await go('unavailable.html?reason=down&next=events.html');
  check('the heading takes focus on load', await evaluate(`document.activeElement?.tagName === 'H1' && document.activeElement.closest('[data-reason]:not([hidden])') !== null`));
  check('the status line is a live status region', (await evaluate(`document.getElementById('status').getAttribute('role')`)) === 'status');
  check('the retry button can be reached by keyboard', await evaluate(`(() => { const b = document.getElementById('retry'); b.focus(); return document.activeElement === b; })()`));
  check('no technical words on the down screen', !(await evaluate(`/HTTP|503|status|stack|https?:/i.test(document.querySelector('.auth-card').innerText)`)));

  // 3. Layout at 320px: no sideways scroll, and the retry button is a 48px touch target.
  await viewport(320, 640);
  await go('unavailable.html?reason=down&next=events.html');
  check('320px: no sideways scroll', await evaluate(`document.documentElement.scrollWidth <= document.documentElement.clientWidth`));
  check('320px: the retry button is at least 48px high', await evaluate(`document.getElementById('retry').getBoundingClientRect().height >= 48`));
  await viewport(390, 844);

  // 4. Japanese.
  await useLanguage('ja');
  await go('unavailable.html?reason=down&next=events.html');
  check('Japanese: the down heading is translated', (await visibleHeading()) === 'サービスが一時的に利用できません', await visibleHeading());
  await useLanguage('fr');

  // 5. Returning to the page the person was on.
  state.check = 'down';
  await go('unavailable.html?reason=down&next=sign-in.html');
  state.check = 'ok';
  await click('#retry');
  check('returns to next when GET /api/me/ answers 401, without /health/', await until(async () => (await path()) === '/sign-in.html') && !state.log.some((entry) => entry.includes('/health/')), await path());

  state.check = 'down';
  await go('unavailable.html?reason=down&next=https://evil.example/');
  state.check = 'ok';
  await click('#retry');
  check('an unsafe next falls back to events.html, never another site', await until(async () => (await path()) === '/events.html') && (await evaluate('location.origin')) === ORIGIN, await path());
  state.check = 'down';

  await go('unavailable.html?reason=down&next=events.html');
  await click('#retry');
  await sleep(300);
  check('still down: the page stays and says it is checking again', (await text('#status')).length > 0 && (await path()) === '/unavailable.html', await text('#status'));

  // 6. A real page sends an outage here, through the boot path.
  state.check = 'down';
  state.outage = 'network';
  await go('events.html');
  check('a page with no answer from the API goes to the waking screen', await until(async () => (await path()) === '/unavailable.html'), await path());
  check('...with next set to the page it was on', (await search()).includes('next=events.html') && (await search()).includes('reason=waking'), await search());

  state.outage = 'unavailable';
  await go('events.html');
  check('a 503 from the API goes to the temporarily unavailable screen', await until(async () => (await search()).includes('reason=down')), await search());
  state.outage = null;

  // 7. Nothing else: the unavailable page only ever asks for the profile.
  state.log.length = 0;
  await go('unavailable.html?reason=down&next=events.html');
  // The first automatic check comes 3 s after the page loads (POLL_MS[0]).
  await until(async () => state.log.length > 0, 6000);
  await sleep(300);
  check('the unavailable page only calls /api/me/', state.log.length > 0 && state.log.every((entry) => entry === 'GET /api/me/'), state.log.join(', '));

  // 8. In place: one load fails on a page that loaded fine. The page keeps its header and shows the panel.
  state.failPaths = ['/api/events/'];
  await go('events.html');
  check('a failing list shows the panel in place of the page body', await until(() => evaluate(`!!document.querySelector('.outage-panel')`), 12_000));
  check('...with the same words as the down screen', (await text('.outage-panel h2')) === 'Le service est momentanément indisponible', await text('.outage-panel h2'));
  check('...the header stays, the body is hidden', (await evaluate(`!document.querySelector('.site-header').hidden && document.querySelectorAll('[data-outage-hidden]').length > 0`)));
  check('...the heading takes focus', await evaluate(`document.activeElement?.tagName === 'H2' && document.activeElement.closest('.outage-panel') !== null`));
  state.failPaths = [];
  await click('.outage-panel button');
  check('retry after recovery removes the panel and shows the body again', await until(() => evaluate(`!document.querySelector('.outage-panel') && document.querySelectorAll('[data-outage-hidden]').length === 0`), 12_000));

  state.forbidden = '/api/events/';
  await go('events.html');
  check('a refusal (not an outage) keeps the inline message and no panel', await until(async () => (await text('#error')) === 'Introuvable.', 12_000) && !(await evaluate(`!!document.querySelector('.outage-panel')`)), await text('#error'));
  state.forbidden = null;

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
