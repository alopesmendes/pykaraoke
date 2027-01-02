// The unavailable page: one screen per reason, a check to know when the server is back, and a return to `next`.
import { bootPublic } from '../ui/layout.js';
import { queryParam } from '../ui/dom.js';
import { safeNext, serverAnswers } from '../ui/feedback.js';
import { t } from '../i18n.js';
import { POLL_MS, POLL_EVERY_MS, PAGE_GIVE_UP_MS } from '../config.js';

const REASONS = ['waking', 'down', 'offline', 'error'];
const asked = queryParam('reason');
const reason = REASONS.includes(asked) ? asked : 'error';
const next = safeNext(queryParam('next')) ?? 'events.html';

await bootPublic();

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

// Asks the API once. Goes back to `next` when it answers, and keeps polling otherwise.
async function check() {
  if (checking) return;
  checking = true;
  retry.setAttribute('aria-busy', 'true');
  say(t('unavailable.checking'));
  attempts += 1;
  const back = await serverAnswers();
  checking = false;
  retry.removeAttribute('aria-busy');
  if (back) location.replace(next);
  else schedule();
}

// The next automatic check: 3 s, 6 s, then every 10 s. After 3 minutes the checks stop; the button stays.
function schedule() {
  clearTimeout(timer);
  if (Date.now() - startedAt >= PAGE_GIVE_UP_MS) {
    say(t('unavailable.stopped'));
    return;
  }
  const wait = attempts < POLL_MS.length ? POLL_MS[attempts] : POLL_EVERY_MS;
  say(t('unavailable.retrying'));
  timer = setTimeout(check, wait);
}

retry.addEventListener('click', () => {
  clearTimeout(timer);
  check();
});

schedule();
