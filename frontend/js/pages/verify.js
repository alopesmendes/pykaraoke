// Verification: type an email address, get a 6-digit code, type it in a dialog that Escape does not close.
// The server keeps every rule (lifetime, tries, re-sends). This page asks and shows, and counts the
// seconds from the dates the server gives. The address is kept in memory only, so a re-send in the same
// visit can reuse it; after a reload the person types it again.
import { api } from '../api.js';
import { icon } from '../icons.js';
import { signOut } from '../session.js';
import { bootVerify } from '../ui/layout.js';
import { errorMessage } from '../ui/feedback.js';
import { actionButton, el, pageUrl, span } from '../ui/dom.js';
import { currentLang, t } from '../i18n.js';
import { errorKey, hasLiveCode, isCodeShape, resendState } from '../verification.js';

const STATUS_URL = '/api/me/verification/';
const CONFIRM_URL = '/api/me/verification/confirm/';
const byId = (id) => document.getElementById(id);

const sendForm = byId('send-form');
const emailInput = byId('email');
const sendNotice = byId('send-notice');
const sendError = byId('send-error');
const dialog = byId('code-dialog');
const codeForm = byId('code-form');
const codeInput = byId('code');
const codeNotice = byId('code-notice');
const codeError = byId('code-error');
const confirmButton = byId('confirm');
const resendButton = byId('resend');
const resendCount = byId('resend-note');
const noResend = byId('no-resend');

let status = null; // the last answer of GET /api/me/verification/
let contact = ''; // the address, in memory only
let leaving = false; // true while the dialog is allowed to close
let timer = null;

const goHome = () => location.replace(pageUrl('events.html'));

// Every note is an icon and a `.note__text`. Setting the text shows it, an empty text hides it.
function showNote(note, text) {
  note.querySelector('.note__text').textContent = text ?? '';
  note.hidden = !text;
}

function errorText(err) {
  const key = errorKey(err);
  return key ? t(key) : errorMessage(err);
}

// "A problem? Contact an admin", a button that asks again, and sign-out. Built twice, because the dialog
// covers the page. `primary` is the screen where no code can be sent: it is then the way forward.
function fillHelp(slot, { primary = false } = {}) {
  slot.classList.toggle('verify-help--primary', primary);
  const answer = el('p', 'note', icon('info'), el('span', 'note__text'));
  answer.setAttribute('role', 'status');
  answer.hidden = true;
  const check = actionButton(
    t('verify.checkAgain'),
    primary ? 'button--filled' : 'button--container',
    async () => {
      showNote(answer, '');
      try {
        const me = await api('/api/me/');
        if (me.is_verified) goHome();
        else showNote(answer, t('verify.notYet'));
      } catch (err) {
        showNote(answer, errorMessage(err));
      }
    },
    'refresh',
  );
  const out = actionButton(t('account.signOut'), primary ? 'button--outline' : 'button--text', signOut, 'logout');
  slot.replaceChildren(
    el('p', 'verify-help__text', icon('help'), span(t('verify.problem'))),
    el('div', 'verify-help__actions', check, out),
    answer,
  );
}

// ---- The dialog ----

function renderDialog() {
  const now = Date.now();
  const live = hasLiveCode(status, now);
  confirmButton.disabled = !live || !isCodeShape(codeInput.value);
  showNote(codeNotice, live ? '' : t('verify.expired'));
  const resend = resendState(status, now);
  resendButton.hidden = !resend.visible;
  resendButton.disabled = resend.wait > 0;
  resendButton.replaceChildren(
    icon(resend.wait > 0 ? 'timer' : 'refresh'),
    span(resend.wait > 0 ? t('verify.resendIn', { seconds: resend.wait }) : t('verify.resend')),
  );
  resendCount.hidden = !resend.visible;
  resendCount.textContent = resend.visible ? t('verify.resendsLeft', { count: status.resends_left }) : '';
  noResend.hidden = resend.visible;
}

function openCodeDialog() {
  codeInput.value = '';
  showNote(codeError, '');
  leaving = false;
  if (!dialog.open) dialog.showModal();
  renderDialog();
  clearInterval(timer);
  timer = setInterval(renderDialog, 1000);
  codeInput.focus();
}

function closeCodeDialog() {
  leaving = true;
  clearInterval(timer);
  dialog.close();
}

// Escape asks the dialog to cancel: refuse. Some browsers close it anyway on a second Escape, so a
// close that was not ours opens it again.
dialog.addEventListener('cancel', (event) => event.preventDefault());
dialog.addEventListener('close', () => {
  if (!leaving) dialog.showModal();
});

codeInput.addEventListener('input', () => {
  codeInput.value = codeInput.value.replace(/[^0-9]/g, '');
  renderDialog();
});

// ---- Talking to the API ----

async function refreshStatus() {
  try {
    status = await api(STATUS_URL);
  } catch {
    // The old answer stays: the next action tells the person what went wrong.
  }
}

async function sendCode(address) {
  const sent = await api(STATUS_URL, {
    method: 'POST',
    body: { channel: 'email', contact: address, language: currentLang() },
  });
  contact = address;
  status = { ...status, expires_at: sent.expires_at, resend_at: sent.resend_at, resends_left: sent.resends_left };
}

// A refused or failed send. The server may have counted it anyway, so ask where things stand.
async function onSendError(err, where) {
  if (err.code === 'already_verified') {
    goHome();
    return;
  }
  await refreshStatus();
  showNote(where, errorText(err));
  if (dialog.open) renderDialog();
}

function backToForm(notice) {
  closeCodeDialog();
  emailInput.value = contact;
  showNote(sendNotice, notice);
  emailInput.focus();
}

sendForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  showNote(sendError, '');
  showNote(sendNotice, '');
  try {
    await sendCode(emailInput.value.trim());
    openCodeDialog();
  } catch (err) {
    await onSendError(err, sendError);
  }
});

resendButton.addEventListener('click', async () => {
  showNote(codeError, '');
  if (!contact) {
    backToForm(t('verify.retype'));
    return;
  }
  try {
    await sendCode(contact);
    codeInput.value = '';
    renderDialog();
  } catch (err) {
    await onSendError(err, codeError);
  }
});

codeForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  showNote(codeError, '');
  try {
    await api(CONFIRM_URL, { method: 'POST', body: { code: codeInput.value } });
    goHome();
  } catch (err) {
    if (err.code === 'already_verified') {
      goHome();
      return;
    }
    showNote(codeError, errorText(err));
    codeInput.value = '';
    renderDialog();
    codeInput.focus();
  }
});

byId('change-email').addEventListener('click', () => backToForm(''));

// ---- Start ----

async function start() {
  fillHelp(byId('page-help'));
  fillHelp(byId('dialog-help'));
  try {
    status = await api(STATUS_URL);
  } catch (err) {
    showNote(byId('page-error'), errorMessage(err));
    return;
  }
  if (status.channels.length === 0) {
    // No way to receive a code: asking an admin is the way forward, so it gets the main buttons.
    byId('verify-badge').hidden = true;
    byId('unavailable').hidden = false;
    fillHelp(byId('page-help'), { primary: true });
    return;
  }
  sendForm.hidden = false;
  // A reload while a code is still live reopens the dialog.
  if (hasLiveCode(status)) openCodeDialog();
}

if (await bootVerify()) await start();
