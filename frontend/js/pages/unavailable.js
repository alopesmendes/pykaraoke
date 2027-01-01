// The unavailable page: one screen per reason, a health check to know when the server is back, and a return to `next`.
// It calls only /health/ (public, touches nothing) and never redirects on its own failure, so it cannot loop.
import { api } from '../api.js';
import { bootPublic } from '../ui/layout.js';
import { queryParam } from '../ui/dom.js';
import { safeNext } from '../ui/feedback.js';
import { t } from '../i18n.js';
import { HEALTH_POLL_MS, HEALTH_POLL_EVERY_MS, HEALTH_GIVE_UP_MS } from '../config.js';

const REASONS = ['waking', 'down', 'offline', 'error'];
const asked = queryParam('reason');
const reason = REASONS.includes(asked) ? asked : 'error';
const next = safeNext(queryParam('next')) ?? 'events.html';

await bootPublic({ wake: false });

for (const section of document.querySelectorAll('[data-reason]')) {
  section.hidden = section.dataset.reason !== reason;
}
document.getElementById('error-code').textContent = reason === 'error' ? t('unavailable.code', { code: 500 }) : '';

const status = document.getElementById('status');
const retry = document.getElementById('retry');
// The waking screen waits on its own: no button there.
retry.hidden = reason === 'waking';
document.querySelector(`[data-reason="${reason}"] h1`).focus();

const startedAt = Date.now();
let attempts = 0;
let timer = null;
let checking = false;

function say(text) {
  status.textContent = text;
}

// Asks /health/ once. Goes back to `next` when the server answers "ok", and keeps polling otherwise.
async function check() {
  if (checking) return;
  checking = true;
  retry.setAttribute('aria-busy', 'true');
  say(t('unavailable.checking'));
  attempts += 1;
  try {
    const health = await api('/health/', { auth: false, retry: false });
    if (health?.status === 'ok') {
      location.replace(next);
      return;
    }
  } catch {
    // Still down: the schedule below asks again.
  } finally {
    checking = false;
    retry.removeAttribute('aria-busy');
  }
  schedule();
}

// The next automatic check: 3 s, 6 s, then every 10 s. After 3 minutes the checks stop; the button stays.
function schedule() {
  clearTimeout(timer);
  if (Date.now() - startedAt >= HEALTH_GIVE_UP_MS) {
    say(t('unavailable.stopped'));
    return;
  }
  const wait = attempts < HEALTH_POLL_MS.length ? HEALTH_POLL_MS[attempts] : HEALTH_POLL_EVERY_MS;
  say(t('unavailable.retrying'));
  timer = setTimeout(check, wait);
}

retry.addEventListener('click', () => {
  clearTimeout(timer);
  check();
});

schedule();
