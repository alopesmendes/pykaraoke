// Browser run of the design system over every page, in headless Chrome, against a mock API.
//
//   npm run e2e                    (from frontend/, runs this file after the verification run)
//   CHROME_PATH=/path/to/chrome npm run e2e
//
// Not part of `npm test`: it needs Chrome. Each page is loaded in French and Japanese, in light and dark
// themes, and measured at 320, 390, 768 and 1280px. The mock API answers on http://localhost:8000.
//
// What it proves that the node tests cannot: no horizontal scroll outside `.table-scroll`, no clipped
// text at 200% size, 48px touch targets, visible keyboard focus, status chips with an icon and a label,
// the reduced-motion rule, the fonts load from the frontend folder with no outside request, the h1 sizes
// per breakpoint, and the components' states (pressed chips, disabled steppers).

import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { access, mkdtemp, readdir, readFile, rm } from 'node:fs/promises';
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
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.txt': 'text/plain' };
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

// ---------- the mock API: the routes these pages call ----------
const MARIE = '11111111-1111-4111-8111-111111111111';
const PAUL = '22222222-2222-4222-8222-222222222222';
const EVENT = {
  id: 1, title: 'Soirée Showa & Pop 90s', place: 'Salon Akatsuki, Lyon 3e', starts_at: '2027-01-23T19:00:00+01:00',
  duration_minutes: 180, capacity: 18, seats_taken: 14, signup_deadline: '2027-01-22T20:00:00+01:00', is_closed: false,
};
const USERS = [
  { id: MARIE, pseudo: 'marie', fullname: 'Marie Curie', created_at: '2027-01-01T10:00:00Z', karaoke_count: 0, is_globally_banned: false, is_verified: false, is_staff: false, event_status: null },
  { id: PAUL, pseudo: 'paul', fullname: 'Paul Dirac', created_at: '2027-01-02T10:00:00Z', karaoke_count: 1, is_globally_banned: false, is_verified: true, is_staff: false, event_status: 'going' },
];
const SONGS = [
  { id: 11, url: 'https://www.youtube.com/watch?v=aaaaaaaaaaa', title: 'Plastic Love', duration_seconds: 245, owner_pseudo: 'marie', is_mine: true, co_singers: [], position: 1 },
  { id: 12, url: 'https://youtu.be/bbbbbbbbbbb', title: 'Mr. Blue Sky', duration_seconds: 310, owner_pseudo: 'paul', is_mine: false, co_singers: [], position: 2 },
];
const state = { verified: true, staff: false, code: '123456' };

function route(path, method) {
  if (path === '/api/me/') return [200, { pseudo: 'marie', fullname: 'Marie Curie', is_staff: state.staff, is_verified: state.verified }];
  if (path === '/api/me/verification/' && method === 'GET') {
    return [200, { channels: ['email'], expires_at: null, resend_at: null, resends_left: 4 }];
  }
  if (path === '/api/events/') return [200, [EVENT]];
  if (path === '/api/events/1/') return [200, EVENT];
  if (path === '/api/events/1/participation/') {
    return [200, { event_id: 1, intent: 'going', placement: 'accepted', invites: 0, place: EVENT.place, starts_at: EVENT.starts_at }];
  }
  if (path === '/api/me/participations/') {
    return [200, [{ id: 1, title: EVENT.title, place: EVENT.place, starts_at: EVENT.starts_at, placement: 'accepted', intent: 'going', invites: 0, is_banned: false }]];
  }
  if (path === '/api/events/1/playlist/budget/') {
    return [200, { share_seconds: 1800, used_seconds: 1080, remaining_share_seconds: 720, approx_songs: 3, event_remaining_seconds: 4680 }];
  }
  if (path === '/api/events/1/playlist/') return [200, { count: SONGS.length, results: SONGS }];
  if (path === '/api/events/1/playlist/duet-requests/') return [200, []];
  if (path === '/api/admin/dashboard/') {
    return [200, { users: 2, globally_banned_users: 0, open_events: 1, closed_events: 0, signups: { going: 1, waiting: 0, not_going: 0, refused: 0 }, event_bans: 0 }];
  }
  if (path === '/api/admin/events/') return [200, [EVENT]];
  if (path === '/api/admin/events/1/participations/') {
    return [200, { capacity: 18, seats_taken: 14, rows: [
      { participant_id: MARIE, pseudo: 'marie', fullname: 'Marie Curie', intent: 'going', invites: 0, placement: 'accepted', signed_up_at: '2027-01-02T10:00:00Z' },
    ] }];
  }
  if (path === '/api/admin/participants/') return [200, { count: USERS.length, page: 1, page_size: 20, results: USERS }];
  const detail = path.match(/^\/api\/admin\/participants\/([^/]+)\/$/);
  if (detail) {
    const user = USERS.find((u) => u.id === detail[1]);
    return user ? [200, { ...user, events: [{ event_id: 1, title: EVENT.title, starts_at: EVENT.starts_at, intent: 'going', invites: 0, placement: 'accepted', is_banned: false }] }] : [404, { detail: 'x' }];
  }
  return [404, { detail: `no mock for ${path}` }];
}

// ---------- the pages and their sessions ----------
const PAGES = [
  { path: 'sign-in.html', signedIn: false },
  { path: 'sign-up.html', signedIn: false },
  { path: 'verify.html', signedIn: true, verified: false },
  { path: 'events.html', signedIn: true },
  { path: 'event.html?id=1', signedIn: true },
  { path: 'playlist.html?id=1', signedIn: true },
  { path: 'history.html', signedIn: true },
  { path: 'admin/events.html', signedIn: true, staff: true },
  { path: 'admin/roster.html?id=1', signedIn: true, staff: true },
  { path: 'admin/participants.html', signedIn: true, staff: true },
  { path: `admin/participant.html?id=${MARIE}`, signedIn: true, staff: true },
];
const WIDTHS = [320, 390, 768, 1280];
// ONLY=<path part> runs one page in French and light only, for diagnosis.
const ONLY = process.env.ONLY ?? null;

// ---------- Chrome, over a pipe ----------
const profile = await mkdtemp(join(tmpdir(), 'pykaraoke-design-e2e-'));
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
const check = (name, pass, extra = '') => {
  results.push({ name, pass });
  if (!pass || process.env.VERBOSE) console.log(`${pass ? 'PASS' : 'FAIL'}  ${name}${extra ? `  [${extra}]` : ''}`);
};

// In-page measurements. Each returns plain data, so the run reads the same answer the user would see.
const OVERFLOW = `(() => {
  const W = document.documentElement.clientWidth;
  // Text that does not wrap pushes past its box without making the box wider, so the text itself is measured too.
  const textOver = [...document.querySelectorAll('body *')].filter((e) => {
    if (e.closest('.table-scroll') || e.closest('dialog:not([open])')) return false;
    if (![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) return false;
    const range = document.createRange();
    range.selectNodeContents(e);
    return range.getBoundingClientRect().right > W + 1;
  });
  const bad = [...document.querySelectorAll('body *')].filter((e) => {
    const r = e.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return false;
    if (e.closest('.table-scroll') || e.closest('dialog:not([open])')) return false;
    return r.right > W + 1 || r.left < -1;
  });
  const wide = [...document.querySelectorAll('body *')].filter((e) => e.getBoundingClientRect().right > W + 1 && (!e.closest('.table-scroll') || e.classList.contains('table-scroll'))).slice(0, 4).map((e) => e.tagName + '.' + String(e.className) + ' right=' + Math.round(e.getBoundingClientRect().right) + ' W=' + W);
  return { page: document.documentElement.scrollWidth > W + 1, text: textOver.slice(0, 3).map((e) => e.tagName + '.' + String(e.className) + ':' + e.textContent.trim().slice(0, 24)), sw: document.documentElement.scrollWidth, W, bodySw: document.body.scrollWidth, elements: bad.slice(0, 3).map((e) => e.tagName + '.' + String(e.className)), wide };
})()`;
const SMALL_TARGETS = `[...document.querySelectorAll('button, a.button, .chip')]
  .filter((e) => e.getClientRects().length > 0 && !e.closest('dialog:not([open])') && e.getBoundingClientRect().height < 47.5)
  .slice(0, 5).map((e) => e.tagName + '.' + String(e.className) + ' ' + Math.round(e.getBoundingClientRect().height))`;
const CHIPS = `[...document.querySelectorAll('.chip-status')].filter((c) => !c.querySelector('svg') || !c.textContent.trim()).length`;

// ---------- Static checks: the spec tables, the stylesheet and the markup ----------
// The expected values are read from the spec, so the spec stays the one source.
const SPEC = await readFile(join(FRONTEND, 'design/pykaraoke_design_system_v2_foundations_specs.md'), 'utf8');
const TOKEN_ROWS = [...SPEC.matchAll(/^\| \*\*[^|]+\*\* \| `(--color-[\w-]+)` \| `#([0-9A-Fa-f]{6})` \| `#([0-9A-Fa-f]{6})` \|/gm)]
  .map((m) => ({ token: m[1], light: m[2].toLowerCase(), dark: m[3].toLowerCase() }));
const CONTRAST_ROWS = [...SPEC.matchAll(/^\| `([\w-]+)` \/ `([\w-]+)`[^|]*\|[^|]*\|[^|]*\| >= ([\d.]+):1/gm)]
  .map((m) => ({ fg: m[1], bg: m[2], min: Number(m[3]) }));
const TYPE_ROWS = [...SPEC.matchAll(/^\| \*\*(\w+)\*\* \|[^|]*\(`([\d.]+)rem`\)[^|]*\|[^|]*\(`([\d.]+)rem`\)[^|]*\| (\d+)[^|]*\|/gm)]
  .map((m) => ({ role: m[1].toLowerCase(), mobile: Number(m[2]), desktop: Number(m[3]), weight: Number(m[4]) }));

// WCAG 2.1 relative luminance and contrast ratio.
const luminance = (hex) => {
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(hex.slice(1 + i, 3 + i), 16) / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (a, b) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

check('spec: the colour, contrast and type tables parse in full', TOKEN_ROWS.length >= 36 && CONTRAST_ROWS.length >= 20 && TYPE_ROWS.length === 7,
  `${TOKEN_ROWS.length} colour, ${CONTRAST_ROWS.length} pairs, ${TYPE_ROWS.length} roles`);

const COMPONENTS_CSS = await readFile(join(FRONTEND, 'css/components.css'), 'utf8');
const hexInComponents = COMPONENTS_CSS.match(/#[0-9A-Fa-f]{3,8}\b/g) ?? [];
check('tokens: no hex value in a component rule', hexInComponents.length === 0, hexInComponents.slice(0, 3).join(' '));
check('tokens: scripts/make-tokens.mjs is retired', !existsSync(join(FRONTEND, 'scripts/make-tokens.mjs')));

const APP_PAGES = (await readdir(FRONTEND, { recursive: true }))
  .filter((f) => f.endsWith('.html') && !f.startsWith('design/') && !f.startsWith('node_modules'));
const markup = await Promise.all(APP_PAGES.map(async (f) => [f, await readFile(join(FRONTEND, f), 'utf8')]));
const tagsMatching = (re) => markup.flatMap(([f, text]) => [...text.matchAll(re)].map((m) => [f, m[0]]));

const dialogs = tagsMatching(/<dialog\b[^>]*>/g);
check('aria: every dialog is aria-modal="true"', dialogs.length > 0 && dialogs.every(([, t]) => t.includes('aria-modal="true"')),
  dialogs.filter(([, t]) => !t.includes('aria-modal="true"')).map(([f]) => f).join(' '));
const errors = tagsMatching(/<\w+\b[^>]*\bclass="error"[^>]*>/g);
check('aria: every error message is role="alert"', errors.length > 0 && errors.every(([, t]) => t.includes('role="alert"')),
  errors.filter(([, t]) => !t.includes('role="alert"')).map(([f]) => f).join(' '));
const bars = tagsMatching(/<\w+\b[^>]*role="progressbar"[^>]*>/g);
check('aria: every progressbar has its min and max', bars.length > 0 && bars.every(([, t]) => t.includes('aria-valuemin=') && t.includes('aria-valuemax=')),
  bars.filter(([, t]) => !(t.includes('aria-valuemin=') && t.includes('aria-valuemax='))).map(([f]) => f).join(' '));

try {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const cdp = (method, params) => send(method, params, sessionId);

  const evaluate = async (expression) => {
    const r = await cdp('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(`page error: ${r.exceptionDetails.exception?.description ?? r.exceptionDetails.text}`);
    return r.result.value;
  };

  // Stands in for YouTube's player script: it draws a marker where the video goes, and says it is playing.
  const FAKE_YOUTUBE = `window.YT = { Player: function (node, options) {
      const video = document.createElement('div');
      video.className = 'fake-video';
      video.textContent = options.videoId;
      node.replaceWith(video);
      this.destroy = () => video.remove();
      // As the real one: the controls exist once it is ready.
      setTimeout(() => {
        this.playVideo = () => { video.dataset.playing = 'true'; options.events.onStateChange({ data: 1 }); };
        this.pauseVideo = () => { video.dataset.playing = 'false'; options.events.onStateChange({ data: 2 }); };
        this.playVideo();
        options.events.onReady();
        if (window.blockAutoplay) { video.dataset.playing = 'false'; options.events.onAutoplayBlocked(); }
      }, 50);
    } };
    window.onYouTubeIframeAPIReady();`;

  const pageErrors = [];
  const outsideRequests = [];
  listeners.push((msg) => {
    if (msg.sessionId !== sessionId) return;
    if (msg.method === 'Runtime.exceptionThrown') pageErrors.push(msg.params.exceptionDetails.exception?.description ?? msg.params.exceptionDetails.text);
    if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') pageErrors.push(msg.params.args.map((a) => a.value ?? a.description).join(' '));
    if (msg.method === 'Network.requestWillBeSent') {
      const host = new URL(msg.params.request.url).hostname;
      if (!['localhost', '127.0.0.1', ''].includes(host)) outsideRequests.push(msg.params.request.url);
    }
    if (msg.method !== 'Fetch.requestPaused') return;
    const { requestId, request } = msg.params;
    if (request.url.startsWith('https://www.youtube.com/')) {
      if (state.youtube === 'down') cdp('Fetch.failRequest', { requestId, errorReason: 'ConnectionRefused' });
      else if (state.youtube === 'slow') state.held = requestId; // the test answers it
      else {
        cdp('Fetch.fulfillRequest', {
          requestId,
          responseCode: 200,
          responseHeaders: [{ name: 'Content-Type', value: 'text/javascript' }],
          body: Buffer.from(state.youtube === 'half' ? 'window.YT = { loading: 1 };' : FAKE_YOUTUBE).toString('base64'),
        });
      }
      return;
    }
    const cors = [
      { name: 'Access-Control-Allow-Origin', value: ORIGIN },
      { name: 'Access-Control-Allow-Headers', value: 'authorization, content-type, accept' },
      { name: 'Access-Control-Allow-Methods', value: 'GET, POST, PATCH, DELETE, OPTIONS' },
    ];
    if (request.method === 'OPTIONS') {
      cdp('Fetch.fulfillRequest', { requestId, responseCode: 204, responseHeaders: cors });
      return;
    }
    const [code, body] = route(new URL(request.url).pathname, request.method);
    cdp('Fetch.fulfillRequest', {
      requestId,
      responseCode: code,
      responseHeaders: [...cors, { name: 'Content-Type', value: 'application/json' }],
      body: Buffer.from(JSON.stringify(body)).toString('base64'),
    });
  });

  await cdp('Page.enable');
  await cdp('Runtime.enable');
  await cdp('Network.enable');
  await cdp('Fetch.enable', { patterns: [{ urlPattern: `${API_ORIGIN}/*` }, { urlPattern: 'https://www.youtube.com/*' }] });

  // The session, the language and the theme are set before each page loads.
  let sessionScript = null;
  const useSession = async ({ signedIn, lang, theme }) => {
    if (sessionScript) await cdp('Page.removeScriptToEvaluateOnNewDocument', { identifier: sessionScript });
    const tokens = signedIn ? `localStorage.setItem('pykaraoke.tokens', JSON.stringify({access:'a',refresh:'r'}));` : 'localStorage.removeItem("pykaraoke.tokens");';
    ({ identifier: sessionScript } = await cdp('Page.addScriptToEvaluateOnNewDocument', {
      source: `${tokens} localStorage.setItem('pykaraoke.lang','${lang}'); localStorage.setItem('pykaraoke.theme','${theme}');`,
    }));
  };
  const go = async (path) => { await cdp('Page.navigate', { url: `${ORIGIN}/${path}` }); await sleep(800); };
  const viewport = (width) => cdp('Emulation.setDeviceMetricsOverride', { width, height: 800, deviceScaleFactor: 1, mobile: width < 600 });
  const press = async (key, code, keyCode) => {
    for (const type of ['keyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: keyCode });
    await sleep(120);
  };
  const pathOf = () => evaluate('location.pathname');
  const has = (selector) => evaluate(`!!document.querySelector('${selector}')`);
  const text = (selector) => evaluate(`document.querySelector('${selector}')?.textContent.replace(/\\s+/g, ' ').trim() ?? null`);

  // ---------- 1. Every page, both themes, both languages, four widths ----------
  const lightBackground = {};
  for (const lang of ONLY ? ['fr'] : ['fr', 'ja']) {
    for (const theme of ONLY ? ['light'] : ['light', 'dark']) {
      for (const page of PAGES.filter((p) => !ONLY || p.path.includes(ONLY))) {
        state.verified = page.verified ?? true;
        state.staff = page.staff ?? false;
        await useSession({ signedIn: page.signedIn, lang, theme });
        pageErrors.length = 0;
        await viewport(WIDTHS[0]);
        await go(page.path);
        const label = `${page.path} ${lang} ${theme}`;
        const background = await evaluate(`getComputedStyle(document.body).backgroundColor`);
        if (theme === 'light') lightBackground[`${page.path} ${lang}`] = background;
        check(`${label}: the dark theme changes the page colours`, theme === 'light' || background !== lightBackground[`${page.path} ${lang}`], background);

        for (const width of WIDTHS) {
          await viewport(width);
          await sleep(120);
          const overflow = await evaluate(OVERFLOW);
          check(`${label} at ${width}: no horizontal scroll outside .table-scroll`, !overflow.page && overflow.elements.length === 0 && overflow.text.length === 0, JSON.stringify(overflow));
          if (width >= 390) {
            const small = await evaluate(SMALL_TARGETS);
            check(`${label} at ${width}: every button and chip is 48px tall`, small.length === 0, small.join(', '));
          }
          if (width === 320) {
            await evaluate(`document.documentElement.style.fontSize = '200%'`);
            await sleep(120);
            const big = await evaluate(OVERFLOW);
            check(`${label}: no clipped text at 200% size, 320px`, !big.page && big.elements.length === 0 && big.text.length === 0, JSON.stringify(big));
                      await evaluate(`document.documentElement.style.fontSize = ''`);
          }
        }
        check(`${label}: every status chip has an icon and a label`, (await evaluate(CHIPS)) === 0);
        check(`${label}: no console error or exception`, pageErrors.length === 0, pageErrors.join(' | '));
      }
    }
  }

  // The pages the table above leaves out: opened once, for their requests only.
  await useSession({ signedIn: true, lang: 'fr', theme: 'light' });
  state.staff = true;
  for (const path of ['404.html', 'forgot-password.html', 'reset-password.html', 'unavailable.html', 'admin/guests.html', 'index.html']) await go(path);
  check('pages: opening them contacts no outside site', outsideRequests.length === 0, [...new Set(outsideRequests)].join(' '));

  // ---------- 1b. The playlist contacts YouTube when someone presses play, not before ----------
  await useSession({ signedIn: true, lang: 'fr', theme: 'light' });
  state.verified = true;
  await viewport(390);
  await go('playlist.html?id=1');
  outsideRequests.length = 0;
  const pressPlay = async () => {
    await evaluate(`document.querySelector('.song-row__tile').click()`);
    await sleep(300);
  };
  state.youtube = 'down';
  await pressPlay();
  check('play: the first press loads the YouTube player', outsideRequests.join() === 'https://www.youtube.com/iframe_api', outsideRequests.join(' '));
  check('play: YouTube cannot be reached, and the row says so', (await text('.song-row__error'))?.startsWith("YouTube n'a pas répondu"), await text('.song-row__error'));
  state.youtube = 'half';
  await pressPlay();
  await sleep(10_200); // the player's own limit
  check('play: YouTube stops halfway, and the row says so too', (await text('.song-row__error'))?.startsWith("YouTube n'a pas répondu"), await text('.song-row__error'));
  state.youtube = 'up';
  await pressPlay();
  check('play: the next press tries again and opens the video', (await has('.fake-video')) && (await evaluate(`document.querySelector('.song-row__error').hidden`)));
  await evaluate(`document.querySelectorAll('.song-row__tile')[1].click()`);
  await sleep(300);
  check('play: another song does not load the script again', outsideRequests.length === 3, outsideRequests.join(' '));
  const label = () => evaluate(`document.querySelector('.song-row__tile').getAttribute('aria-label')`);
  await go('playlist.html?id=1');
  state.youtube = 'slow';
  await pressPlay();
  await pressPlay();
  cdp('Fetch.fulfillRequest', { requestId: state.held, responseCode: 200, responseHeaders: [{ name: 'Content-Type', value: 'text/javascript' }], body: Buffer.from(FAKE_YOUTUBE).toString('base64') });
  await sleep(300);
  check('play: a second press while it loads pauses the video', (await evaluate(`document.querySelector('.fake-video').dataset.playing`)) === 'false' && (await label()).startsWith('Écouter'), await label());
  await pressPlay();
  check('play: the next press plays it', (await evaluate(`document.querySelector('.fake-video').dataset.playing`)) === 'true' && (await label()).startsWith('Mettre en pause'), await label());
  state.youtube = 'up';
  await go('playlist.html?id=1');
  await evaluate('window.blockAutoplay = true');
  await pressPlay();
  check('play: a phone that blocks the start shows play again, for a second press', (await label()).startsWith('Écouter'), await label());

  // ---------- 1c. An invalid reset link: a screen reader is taken to the message ----------
  await useSession({ signedIn: false, lang: 'fr', theme: 'light' });
  await go('reset-password.html');
  check('reset link: an invalid one moves the focus to its message', await evaluate(`document.activeElement?.id === 'invalid-title' && document.activeElement.getClientRects().length > 0`));

  // ---------- 2. Japanese and French both load the pages without the untranslated keys ----------
  await useSession({ signedIn: true, lang: 'ja', theme: 'light' });
  state.verified = true;
  await viewport(390);
  await go('events.html');
  check('Japanese: the page title is translated', (await text('h1')) !== 'Prochaines soirées' && (await text('h1')) !== null, await text('h1'));

  // ---------- 3. Fonts: the three families come from the frontend folder, nothing comes from outside ----------
  await useSession({ signedIn: true, lang: 'fr', theme: 'light' });
  outsideRequests.length = 0;
  await viewport(390);
  await go('events.html');
  await evaluate('document.fonts.ready.then(() => true)');
  const loaded = await evaluate(`[...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family)`);
  for (const family of ['Plus Jakarta Sans', 'IBM Plex Sans', 'IBM Plex Mono']) {
    check(`fonts: ${family} is loaded from frontend/fonts`, loaded.includes(family), JSON.stringify([...new Set(loaded)]));
  }
  check('fonts: no request leaves this machine during a page load', outsideRequests.length === 0, outsideRequests.slice(0, 3).join(' '));

  // ---------- 3b. Tokens and contrast: the page's colours match the spec in both themes, and pass its contrast table ----------
  for (const theme of ['light', 'dark']) {
    await useSession({ signedIn: true, lang: 'fr', theme });
    await viewport(1280);
    await go('events.html');
    const values = await evaluate(`(() => { const cs = getComputedStyle(document.documentElement); const out = {}; for (const n of ${JSON.stringify(TOKEN_ROWS.map((r) => r.token))}) out[n] = cs.getPropertyValue(n).trim().toLowerCase(); return out; })()`);
    const mismatched = TOKEN_ROWS.filter((r) => values[r.token] !== `#${r[theme]}`).map((r) => `${r.token}=${values[r.token]}`);
    check(`tokens: the ${theme} colour roles match the spec (${TOKEN_ROWS.length} roles)`, mismatched.length === 0, mismatched.slice(0, 4).join(' '));
    const failing = CONTRAST_ROWS
      .map((c) => ({ ...c, ratio: contrast(values[`--color-${c.fg}`], values[`--color-${c.bg}`]) }))
      .filter((c) => !(c.ratio >= c.min));
    check(`contrast: the ${theme} pairs of spec 1.2 meet their minimum (${CONTRAST_ROWS.length} pairs)`, failing.length === 0,
      failing.map((c) => `${c.fg}/${c.bg} ${c.ratio.toFixed(2)}`).join(', '));
  }

  // ---------- 4. Type scale: the page title is smaller on a phone than on a desktop ----------
  await viewport(390);
  const mobileH1 = await evaluate(`parseFloat(getComputedStyle(document.querySelector('h1')).fontSize)`);
  await viewport(1280);
  const desktopH1 = await evaluate(`parseFloat(getComputedStyle(document.querySelector('h1')).fontSize)`);
  check('type scale: the h1 is 28px on a phone and 36px from 56rem', mobileH1 === 28 && desktopH1 === 36, `${mobileH1}px / ${desktopH1}px`);
  for (const width of [390, 1280]) {
    await viewport(width);
    const sizes = await evaluate(`(() => { const cs = getComputedStyle(document.documentElement); const out = {}; for (const r of ${JSON.stringify(TYPE_ROWS.map((t) => t.role))}) out[r] = [cs.getPropertyValue('--type-' + r + '-size').trim(), cs.getPropertyValue('--type-' + r + '-weight').trim()]; return out; })()`);
    for (const row of TYPE_ROWS) {
      const want = width < 896 ? row.mobile : row.desktop;
      const [size, weight] = sizes[row.role];
      check(`type scale: ${row.role} is ${want}rem and weight ${row.weight} at ${width}px`, parseFloat(size) === want && Number(weight) === row.weight, `${size} ${weight}`);
    }
  }

  // ---------- 5. Keyboard focus is visible ----------
  await viewport(390);
  await evaluate('document.activeElement?.blur()');
  let focused = null;
  for (let i = 0; i < 12 && !focused; i += 1) {
    await press('Tab', 'Tab', 9);
    focused = await evaluate(`(() => { const e = document.activeElement; if (!e || e === document.body || !e.matches(':focus-visible')) return null; const s = getComputedStyle(e); return { tag: e.tagName, outline: s.outlineStyle, width: parseFloat(s.outlineWidth) }; })()`);
  }
  check('focus: a focused control shows a solid outline of at least 2px', focused?.outline === 'solid' && focused.width >= 2, JSON.stringify(focused));

  // ---------- 5b. Keyboard focus is visible in the dark theme too ----------
  await useSession({ signedIn: true, lang: 'fr', theme: 'dark' });
  await viewport(390);
  await go('events.html');
  let darkFocus = null;
  for (let i = 0; i < 12 && !darkFocus; i += 1) {
    await press('Tab', 'Tab', 9);
    darkFocus = await evaluate(`(() => { const e = document.activeElement; if (!e || e === document.body || !e.matches(':focus-visible')) return null; const s = getComputedStyle(e); return { tag: e.tagName, outline: s.outlineStyle, width: parseFloat(s.outlineWidth) }; })()`);
  }
  check('focus: a focused control shows a solid outline in the dark theme', darkFocus?.outline === 'solid' && darkFocus.width >= 2, JSON.stringify(darkFocus));

  // ---------- 6. Reduced motion stops the transitions ----------
  await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  await go('events.html');
  const reduced = await evaluate(`getComputedStyle(document.querySelector('.chip')).transitionDuration`);
  check('motion: reduced motion makes transitions 1ms', /^0\.00?1s$|^0s$/.test(reduced), reduced);
  await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'no-preference' }] });

  // ---------- 7. ARIA: the current page is marked; chips and steppers carry their states ----------
  await viewport(390);
  await go('events.html');
  check('aria: the current page is marked aria-current="page" in the navigation', (await evaluate(`document.querySelector('a[aria-current="page"]')?.getAttribute('href')`)) === 'events.html');
  const pressed = await evaluate(`(() => { const chips = [...document.querySelectorAll('.chip')]; chips[1].click(); return chips.map((c) => c.getAttribute('aria-pressed')); })()`);
  await sleep(150);
  check('components: the chip filter shows one pressed chip at a time', JSON.stringify(pressed) === '["false","true","false"]' && (await evaluate(`document.querySelectorAll('.chip[aria-pressed="true"]').length`)) === 1, JSON.stringify(pressed));

  await go(`event.html?id=1`);
  check('components: a disabled stepper button is dimmed and not allowed', await evaluate(`(() => { const b = document.getElementById('guest-minus'); const s = getComputedStyle(b); return b.disabled && s.cursor === 'not-allowed' && parseFloat(s.opacity) < 0.5; })()`));
  // The "Je viens" switch is role=switch with aria-checked, and a click turns it off and back on.
  await sleep(200);
  const sw = await evaluate(`(() => { const s = document.getElementById('intent'); const before = s.getAttribute('aria-checked'); s.click(); const off = s.getAttribute('aria-checked'); s.click(); return { role: s.getAttribute('role'), before, off, back: s.getAttribute('aria-checked') }; })()`);
  check('aria: the "Je viens" switch is role=switch, aria-checked, and flips on click', sw.role === 'switch' && sw.before === 'true' && sw.off === 'false' && sw.back === 'true', JSON.stringify(sw));

  // ---------- 7b. ARIA at runtime: the drawer and the progress bars ----------
  state.staff = true;
  state.verified = true;
  await useSession({ signedIn: true, lang: 'fr', theme: 'light' });
  await viewport(390);
  await go('events.html');
  const drawer = await evaluate(`(() => { const b = document.querySelector('[aria-controls="site-drawer"]'); if (!b) return null; const before = b.getAttribute('aria-expanded'); b.click(); return { before, after: b.getAttribute('aria-expanded'), exists: !!document.getElementById('site-drawer') }; })()`);
  check('aria: the drawer toggle sets aria-expanded and names an existing drawer', drawer?.before === 'false' && drawer.after === 'true' && drawer.exists, JSON.stringify(drawer));

  await go('playlist.html?id=1');
  const budget = await evaluate(`(() => { const b = document.getElementById('budget-bar'); return { now: b.getAttribute('aria-valuenow'), min: b.getAttribute('aria-valuemin'), max: b.getAttribute('aria-valuemax') }; })()`);
  check('aria: the playlist budget bar carries its value', budget.now !== null && !Number.isNaN(Number(budget.now)) && budget.min === '0' && budget.max === '100', JSON.stringify(budget));

  await go('admin/roster.html?id=1');
  const seats = await evaluate(`(() => { const p = document.getElementById('seats-progress'); return { role: p.getAttribute('role'), now: p.getAttribute('aria-valuenow'), max: p.getAttribute('aria-valuemax') }; })()`);
  check('aria: the roster seats bar is a progressbar with taken and capacity', seats.role === 'progressbar' && seats.now === '14' && seats.max === '18', JSON.stringify(seats));

  // The history chips narrow the cards: "Absences" hides the accepted event, "Toutes" brings it back.
  await go('history.html');
  const cardCount = () => evaluate(`document.querySelectorAll('#history .event-card').length`);
  const historyStart = await cardCount();
  await evaluate(`document.querySelector('.chips .chip[data-filter="absent"]').click()`);
  await sleep(150);
  const absentCards = await cardCount();
  await evaluate(`document.querySelector('.chips .chip[data-filter="all"]').click()`);
  await sleep(150);
  const historyAll = await cardCount();
  check('history: the filter chips narrow and restore the event cards', historyStart === 1 && absentCards === 0 && historyAll === 1,
    JSON.stringify({ historyStart, absentCards, historyAll }));

  // The roster filters respond to clicks and typing: the chips narrow the rows, and search matches the pseudo.
  const rowCount = () => evaluate(`document.querySelectorAll('#rows tr').length`);
  await go('admin/roster.html?id=1');
  const startRows = await rowCount();
  await evaluate(`document.querySelector('[data-filter="waiting"]').click()`);
  await sleep(150);
  const waitingRows = await rowCount();
  const emptyShown = !(await evaluate(`document.getElementById('empty').hidden`));
  await evaluate(`document.querySelector('[data-filter=""]').click()`);
  await sleep(150);
  const allRows = await rowCount();
  await evaluate(`(() => { const i = document.getElementById('search'); i.value = 'nobody'; i.dispatchEvent(new Event('input')); })()`);
  await sleep(150);
  const searchMiss = await rowCount();
  await evaluate(`(() => { const i = document.getElementById('search'); i.value = 'MARIE'; i.dispatchEvent(new Event('input')); })()`);
  await sleep(150);
  const searchHit = await rowCount();
  check('roster: the filter chips and search narrow and restore the rows',
    startRows === 1 && waitingRows === 0 && emptyShown && allRows === 1 && searchMiss === 0 && searchHit === 1,
    JSON.stringify({ startRows, waitingRows, emptyShown, allRows, searchMiss, searchHit }));

  // The admin events form is two columns on a desktop and one on a phone, and the list count matches its rows.
  await go('admin/events.html');
  await sleep(300);
  const formCols = () => evaluate(`getComputedStyle(document.getElementById('create-form')).gridTemplateColumns.split(' ').length`);
  await viewport(1280);
  const wideCols = await formCols();
  await viewport(390);
  const narrowCols = await formCols();
  await viewport(1280);
  const adminList = await evaluate(`({ count: document.getElementById('count').textContent, rows: document.querySelectorAll('#rows tr').length })`);
  check('admin events: the form is two columns on a desktop and one on a phone; the count matches the rows',
    wideCols === 2 && narrowCols === 1 && adminList.count === String(adminList.rows) && adminList.rows === 1,
    JSON.stringify({ wideCols, narrowCols, adminList }));

  // ---------- 8. The root redirects ----------
  await go('index.html');
  check('index.html: a signed-in account is sent to events.html', (await pathOf()).endsWith('/events.html'), await pathOf());
  await useSession({ signedIn: false, lang: 'fr', theme: 'light' });
  await go('index.html');
  check('index.html: a signed-out visitor is sent to sign-in.html', (await pathOf()).endsWith('/sign-in.html'), await pathOf());

  check('run: no request left this machine', outsideRequests.length === 0);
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
  console.log(`\n${results.length - failed} passed, ${failed} failed (${results.length} checks)`);
  process.exit(failed ? 1 : 0);
}
