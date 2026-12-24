// Browser run of the verification page and the admin validation UI, in headless Chrome, against a mock API.
//
//   npm run e2e                    (from frontend/)
//   npm run e2e -- --shots <dir>   also save a screenshot of each main screen
//   CHROME_PATH=/path/to/chrome npm run e2e
//
// Not part of `npm test`: it needs Chrome and takes about 40 seconds, because it waits out the resend
// countdown. The mock API answers on http://localhost:8000 (the API base for any local host), so no
// backend is needed. Chrome is driven over a pipe with the DevTools protocol, so nothing is installed.
//
// What it proves that the node tests cannot: Escape keeps the dialog open, the resend countdown ticks,
// a reload reopens a live code, the redirects fire, the "no re-send left" and "no channel" screens
// show, and the admin chip, filter and validate button work.

import { spawn } from 'node:child_process';
import { access, mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, extname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const FRONTEND = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const shotsFlag = process.argv.indexOf('--shots');
const SHOTS = shotsFlag > 0 ? resolve(process.argv[shotsFlag + 1]) : null;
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

// ---------- the mock API: just enough of the real one ----------
const MARIE = '11111111-1111-4111-8111-111111111111';
const PAUL = '22222222-2222-4222-8222-222222222222';
const RESEND_WAIT_MS = 4000; // short on purpose; the real wait is 60 seconds
const state = {};

function reset() {
  Object.assign(state, {
    verified: false, staff: false, channels: ['email'], code: null, expiresAt: 0, resendAt: 0, sent: 0, log: [],
    users: [
      { id: MARIE, pseudo: 'marie', fullname: 'Marie Curie', created_at: '2027-01-01T10:00:00Z', karaoke_count: 0, is_globally_banned: false, is_verified: false, is_staff: false, event_status: null },
      { id: PAUL, pseudo: 'paul', fullname: 'Paul Dirac', created_at: '2027-01-02T10:00:00Z', karaoke_count: 1, is_globally_banned: false, is_verified: true, is_staff: false, event_status: null },
    ],
  });
}
reset();

function liveCode() {
  return state.code && Date.now() < state.expiresAt;
}

function verificationStatus() {
  const live = liveCode();
  return {
    channels: state.channels,
    expires_at: live ? new Date(state.expiresAt).toISOString() : null,
    resend_at: live ? new Date(state.resendAt).toISOString() : null,
    resends_left: Math.max(4 - Math.max(state.sent, 1), 0),
  };
}

function route(method, url, body) {
  const path = new URL(url).pathname;
  state.log.push(`${method} ${path}`);
  if (path === '/api/me/') return [200, { pseudo: 'marie', fullname: 'Marie Curie', is_staff: state.staff, is_verified: state.verified }];
  if (path === '/api/me/verification/' && method === 'GET') return [200, verificationStatus()];
  if (path === '/api/me/verification/' && method === 'POST') {
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(body.contact)) return [400, { detail: 'x', code: 'invalid_contact' }];
    if (state.sent >= 4) return [429, { detail: 'x', code: 'no_resend_left' }];
    if (liveCode() && Date.now() < state.resendAt) return [429, { detail: 'x', code: 'too_many_codes' }];
    state.sent += 1;
    state.code = '123456';
    state.expiresAt = Date.now() + 600_000;
    state.resendAt = Date.now() + RESEND_WAIT_MS;
    const { expires_at, resend_at, resends_left } = verificationStatus();
    return [202, { expires_at, resend_at, resends_left }];
  }
  if (path === '/api/me/verification/confirm/') {
    if (body.code === state.code && liveCode()) {
      state.verified = true;
      return [204, null];
    }
    return [400, { detail: 'x', code: 'invalid_code' }];
  }
  if (path === '/api/events/' || path === '/api/me/participations/' || path === '/api/admin/events/') return [200, []];
  if (path === '/api/admin/dashboard/') return [200, { users: 2, globally_banned_users: 0, open_events: 0, closed_events: 0, signups: { going: 0, waiting: 0, not_going: 0, refused: 0 }, event_bans: 0 }];
  if (path === '/api/admin/participants/') {
    const wanted = new URL(url).searchParams.get('status');
    const results = state.users.filter((u) => wanted !== 'unverified' || !u.is_verified);
    return [200, { count: results.length, page: 1, page_size: 20, results }];
  }
  const detail = path.match(/^\/api\/admin\/participants\/([^/]+)\/$/);
  if (detail) {
    const user = state.users.find((u) => u.id === detail[1]);
    return user ? [200, { ...user, events: [] }] : [404, { detail: 'x' }];
  }
  const validate = path.match(/^\/api\/admin\/participants\/([^/]+)\/verification\/$/);
  if (validate) {
    state.users.find((u) => u.id === validate[1]).is_verified = true;
    return [204, null];
  }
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
    const [code, body] = route(request.method, request.url, request.postData ? JSON.parse(request.postData) : {});
    cdp('Fetch.fulfillRequest', {
      requestId,
      responseCode: code,
      responseHeaders: [...cors, { name: 'Content-Type', value: 'application/json' }],
      ...(body !== null && { body: Buffer.from(JSON.stringify(body)).toString('base64') }),
    });
  });

  await cdp('Page.enable');
  await cdp('Runtime.enable');
  await cdp('Fetch.enable', { patterns: [{ urlPattern: `${API_ORIGIN}/*` }] });

  // Every page starts signed in, in the language set here.
  let languageScript = null;
  const useLanguage = async (lang) => {
    if (languageScript) await cdp('Page.removeScriptToEvaluateOnNewDocument', { identifier: languageScript });
    ({ identifier: languageScript } = await cdp('Page.addScriptToEvaluateOnNewDocument', {
      source: `localStorage.setItem('pykaraoke.tokens', JSON.stringify({access:'a',refresh:'r'})); localStorage.setItem('pykaraoke.lang','${lang}');`,
    }));
  };
  await useLanguage('fr');

  const go = async (path) => { await cdp('Page.navigate', { url: `${ORIGIN}/${path}` }); await sleep(900); };
  const viewport = (width, height) => cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 600 });
  const shot = async (name) => {
    if (!SHOTS) return;
    await mkdir(SHOTS, { recursive: true });
    const { data } = await cdp('Page.captureScreenshot', { format: 'png' });
    await writeFile(join(SHOTS, name), Buffer.from(data, 'base64'));
  };
  const pressEscape = async () => {
    for (const type of ['keyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', { type, key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  };
  const typeInto = (selector, text) => evaluate(`(() => { const i = document.querySelector('${selector}'); i.focus(); i.value = ${JSON.stringify(text)}; i.dispatchEvent(new Event('input', {bubbles:true})); })()`);
  const submit = async (formId) => { await evaluate(`document.getElementById('${formId}').requestSubmit()`); await sleep(500); };
  const click = async (selector) => { await evaluate(`document.querySelector('${selector}').click()`); await sleep(500); };
  const text = (selector) => evaluate(`document.querySelector('${selector}')?.textContent.replace(/\\s+/g, ' ').trim() ?? null`);
  const isHidden = (selector) => evaluate(`document.querySelector('${selector}').hidden`);
  const dialogOpen = () => evaluate(`document.getElementById('code-dialog').open`);
  const path = () => evaluate('location.pathname');

  // 1. The form for an unverified account
  await viewport(390, 844);
  await go('verify.html');
  check('form: shown for an unverified account', !(await isHidden('#send-form')));
  check('form: title in French', (await text('#verify-title')) === 'Vérifiez votre compte', await text('#verify-title'));
  check('form: help block tells to contact an admin', (await text('#page-help')).includes('Contactez un administrateur'));
  check('form: the dialog is closed at first', (await dialogOpen()) === false);
  check('form: the mail badge shows above the heading', !(await isHidden('#verify-badge')) && (await evaluate(`!!document.querySelector('#verify-badge svg')`)));
  check('form: the field has its mail icon and the button its send icon', await evaluate(`!!document.querySelector('.input-icon svg') && !!document.querySelector('#send-form button[type=submit] svg')`));
  check('form: the help block uses the tonal and text buttons', await evaluate(`document.querySelector('#page-help button').classList.contains('button--container') && document.querySelector('#page-help .button--text') !== null`));
  await shot('1-form-390.png');

  // 2. A bad address
  await typeInto('#email', 'not-an-address');
  await submit('send-form');
  check('bad address: message shown, no dialog', (await text('#send-error')) === "Cette adresse e-mail n'est pas valide." && !(await dialogOpen()), await text('#send-error'));

  // 3. Send: the dialog opens with a countdown
  await typeInto('#email', 'marie@example.com');
  await submit('send-form');
  check('send: the dialog opens', await dialogOpen());
  check('send: confirm is disabled until 6 digits', await evaluate(`document.getElementById('confirm').disabled`));
  check('send: resend waits, with a countdown', /Renvoyer le code dans \d+ s/.test(await text('#resend')) && (await evaluate(`document.getElementById('resend').disabled`)), await text('#resend'));
  check('send: re-sends left shown', (await text('#resend-note')) === 'Envois restants : 3', await text('#resend-note'));
  await shot('2-dialog-390.png');
  check('dialog: it has no close button, only its five action buttons', (await evaluate(`document.querySelectorAll('#code-dialog button').length`)) === 5);
  check('dialog: the buttons are as wide as the form', await evaluate(`(() => { const form = document.getElementById('code-form').getBoundingClientRect().width; return ['confirm','resend','change-email'].every((id) => document.getElementById(id).getBoundingClientRect().width >= form - 1); })()`));
  check('dialog: the code field is tall and centred', await evaluate(`(() => { const s = getComputedStyle(document.getElementById('code')); return parseFloat(s.height) >= 56 && s.textAlign === 'center'; })()`));

  // 4. Escape cannot close it, pressed several times (a second Escape closes some browsers' dialogs)
  for (let i = 0; i < 4; i += 1) { await pressEscape(); await sleep(250); }
  check('Escape x4: the dialog is still open', await dialogOpen());

  // 5. Wrong code, digits only, then resend once the wait is over
  await typeInto('#code', '000000');
  check('6 digits enable confirm', !(await evaluate(`document.getElementById('confirm').disabled`)));
  await submit('code-form');
  check('wrong code: message shown, dialog stays open', (await text('#code-error')) === "Ce code est incorrect ou n'est plus valable." && (await dialogOpen()), await text('#code-error'));
  await typeInto('#code', 'ab12cd34');
  check('non-digits are stripped from the code field', (await evaluate(`document.getElementById('code').value`)) === '1234');
  await sleep(RESEND_WAIT_MS + 300);
  check('after the wait: resend is ready', (await text('#resend')) === 'Renvoyer le code' && !(await evaluate(`document.getElementById('resend').disabled`)), await text('#resend'));
  await click('#resend');
  check('resend: re-sends left drops to 2', (await text('#resend-note')) === 'Envois restants : 2', await text('#resend-note'));

  // 6. A reload with a live code reopens the dialog; the address is forgotten
  await go('verify.html');
  check('reload with a live code: the dialog reopens', await dialogOpen());
  await sleep(RESEND_WAIT_MS + 300);
  await click('#resend');
  check('resend after a reload: asks for the address again', !(await dialogOpen()) && (await text('#send-notice')).includes('Saisissez de nouveau'), await text('#send-notice'));

  // 7. Change the address, then confirm for real
  await typeInto('#email', 'marie@example.com');
  await sleep(RESEND_WAIT_MS + 300);
  await submit('send-form');
  check('change address: sending again reopens the dialog', await dialogOpen());
  await click('#change-email');
  check('"change address" closes the dialog and shows the form', !(await dialogOpen()) && !(await isHidden('#send-form')));
  await sleep(RESEND_WAIT_MS + 300);
  await submit('send-form');
  await typeInto('#code', '123456');
  await submit('code-form');
  await sleep(500);
  check('right code: goes to the events page', (await path()) === '/events.html', await path());

  // 8. Redirects from the other pages
  state.verified = false;
  await go('events.html');
  check('an unverified account on events.html is sent to verify.html', (await path()) === '/verify.html', await path());
  state.verified = true;
  await go('verify.html');
  check('a verified account on verify.html is sent to events.html', (await path()) === '/events.html', await path());

  // 9. "Check again", for an account an admin validated meanwhile
  state.verified = false; state.code = null; state.sent = 0;
  await go('verify.html');
  await click('#page-help button');
  check('check again, still unverified: says so', (await text('#page-help [role="status"]')) === "Votre compte n'est pas encore validé.", await text('#page-help [role="status"]'));
  state.verified = true;
  await click('#page-help button');
  await sleep(300);
  check('check again, now verified: goes to events', (await path()) === '/events.html');

  // 10. No re-send left: the button gives way to the admin message, and the last code still works
  state.verified = false;
  Object.assign(state, { sent: 4, code: '123456', expiresAt: Date.now() + 600_000, resendAt: Date.now() - 1000 });
  await go('verify.html');
  check('no re-send left: the dialog reopens with the live code', await dialogOpen());
  check('no re-send left: the resend button is hidden', await isHidden('#resend'));
  check('no re-send left: the admin message shows', !(await isHidden('#no-resend')) && (await text('#no-resend')).includes('Vous avez utilisé tous vos envois. Un administrateur peut valider votre compte.'), await text('#no-resend'));
  check('no re-send left: the count line is gone', await isHidden('#resend-note'));
  check('no re-send left: the help block with "check again" is still there', (await text('#dialog-help')).includes('Contactez un administrateur'));
  await shot('3-no-resend-left-390.png');
  await typeInto('#code', '123456');
  await submit('code-form');
  await sleep(500);
  check('no re-send left: the last code still works', (await path()) === '/events.html', await path());

  // 11. No way to receive a code: only the message and the help
  state.verified = false; state.code = null; state.sent = 0; state.channels = [];
  await go('verify.html');
  check('no channel: the form is hidden', await isHidden('#send-form'));
  check('no channel: the unavailable message shows', !(await isHidden('#unavailable')) && (await text('#unavailable')) === "L'envoi de code n'est pas disponible pour le moment.", await text('#unavailable'));
  check('no channel: the admin help is still there', (await text('#page-help')).includes('Contactez un administrateur'));
  check('no channel: the badge is gone, and "check again" and sign-out are the main buttons', (await isHidden('#verify-badge')) && await evaluate(`document.querySelector('#page-help button').classList.contains('button--filled') && document.querySelector('#page-help .button--outline') !== null`));
  await shot('4-no-channel-390.png');
  state.channels = ['email'];

  // 12. Japanese, on a desktop width
  await useLanguage('ja');
  await viewport(1280, 800);
  await go('verify.html');
  check('Japanese: the title is translated', (await text('#verify-title')) === 'アカウントを確認してください', await text('#verify-title'));
  await typeInto('#email', 'marie@example.com');
  await submit('send-form');
  await shot('5-dialog-ja-1280.png');

  // 13. The admin pages
  await useLanguage('fr');
  state.staff = true; state.verified = true;
  await go('admin/participants.html');
  const rows = await evaluate(`[...document.querySelectorAll('#rows tr')].map(r => r.textContent.trim().replace(/\\s+/g,' '))`);
  check('admin list: the unverified user has the "Non vérifié" chip, the other does not', rows[0]?.includes('Non vérifié') && !rows[1]?.includes('Non vérifié'), JSON.stringify(rows));
  check('admin list: the filter offers "Non vérifiés"', await evaluate(`[...document.querySelectorAll('#status option')].some(o => o.value === 'unverified' && o.textContent === 'Non vérifiés')`));
  await shot('6-admin-list-1280.png');
  await go(`admin/participant.html?id=${MARIE}`);
  check('admin detail: unverified chip and the validate button', (await text('#verification-state')).includes('Non vérifié') && !(await isHidden('#validate')));
  await shot('7-admin-detail-1280.png');
  await click('#validate');
  await sleep(400);
  check('admin detail: after validating, a verified chip and no button', (await text('#verification-state')).includes('Vérifié') && (await isHidden('#validate')), await text('#verification-state'));
  check('admin detail: the validate route was called', state.log.includes(`POST /api/admin/participants/${MARIE}/verification/`));

  check('no console error or exception in the whole run', pageErrors.length === 0, pageErrors.join(' | '));
} catch (err) {
  console.error('HARNESS ERROR', err);
  results.push({ name: 'harness', pass: false });
} finally {
  const exited = new Promise((done) => chrome.once('exit', done));
  chrome.kill();
  await Promise.race([exited, sleep(5000)]);
  server.close();
  // Chrome may still be flushing files for a moment, and a leftover temp folder is not a test failure.
  await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }).catch(() => {});
  const failed = results.filter((r) => !r.pass).length;
  console.log(`\n${results.length - failed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
}
