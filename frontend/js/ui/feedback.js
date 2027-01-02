// What tells the user something happened: inline messages, errors, toasts and dialogs.

import { t } from '../i18n.js';
import { api, ApiError, setSlowRequestListener } from '../api.js';
import { pageUrl, el, actionButton } from './dom.js';

export function showMessage(el, text) {
  el.textContent = text ?? '';
  el.hidden = !text;
}

// Maps an ApiError kind to a translated message. Unknown kinds use the generic one.
export function errorMessage(err) {
  const kind = err instanceof ApiError ? err.kind : 'server';
  if (kind === 'network' && err.offline) return t('error.offline');
  return t(`error.${kind}`);
}

// The pages the unavailable screen may send the person back to. Never a URL: only these names.
const RETURN_PAGES = [
  'index.html',
  'sign-in.html',
  'sign-up.html',
  'verify.html',
  'events.html',
  'event.html',
  'playlist.html',
  'history.html',
  'admin/events.html',
  'admin/roster.html',
  'admin/participants.html',
  'admin/participant.html',
];

// Returns the page (and its query) when it is one of RETURN_PAGES, otherwise null.
export function safeNext(value) {
  if (typeof value !== 'string') return null;
  const cut = value.indexOf('?');
  const page = cut === -1 ? value : value.slice(0, cut);
  const query = cut === -1 ? '' : value.slice(cut);
  return RETURN_PAGES.includes(page) ? page + query : null;
}

// Which screen of unavailable.html an API failure gets. A network failure while online is "waking":
// on a free host, an unreachable server is usually one that is asleep.
export function unavailableReason(err) {
  if (err.kind === 'network') return err.offline ? 'offline' : 'waking';
  // A 429 with no code comes from Render while the service wakes (api.js).
  if (err.kind === 'unavailable') return err.status === 429 ? 'waking' : 'down';
  return 'error';
}

// The outage screens, by reason: the same text as unavailable.html.
const OUTAGE_TEXT = {
  waking: { title: 'unavailable.waking.title', body: 'unavailable.waking.body' },
  down: { title: 'unavailable.down.title', body: 'unavailable.down.body' },
  offline: { title: 'unavailable.offline.title', body: 'unavailable.offline.body' },
  error: { title: 'unavailable.error.title', body: 'unavailable.error.body' },
};
const OUTAGE_KINDS = ['network', 'unavailable', 'server'];
const PANEL_CLASS = 'outage-panel';

// The API could not answer, as opposed to refusing.
export function isOutage(err) {
  return err instanceof ApiError && OUTAGE_KINDS.includes(err.kind);
}

// Asks the API once, for the profile without a token: its refusal is an answer, so the server is back.
export async function serverAnswers() {
  try {
    return (await api('/api/me/', { auth: false, retry: false })) !== null; // null: not from the API
  } catch (err) {
    return !isOutage(err); // a refusal is an answer
  }
}

// Puts the outage screen in place of a page body that could not load. The header and footer stay, and so does
// the notice above the page. `retry` runs the load again: the panel goes first, so a page that loads now renders
// as usual. Returns true for an outage. Any other error returns false, and the page shows its own message.
export function showOutagePanel(err, retry) {
  if (!isOutage(err)) return false;
  const main = document.querySelector('.site-main');
  if (!main) return false;
  hideOutagePanel();
  const keys = OUTAGE_TEXT[unavailableReason(err)];
  const heading = el('h2', '', t(keys.title));
  heading.tabIndex = -1;
  const retryButton = actionButton(t('unavailable.retry'), 'button--filled', () => {
    hideOutagePanel();
    retry();
  });
  const panel = el('section', PANEL_CLASS, heading, el('p', '', t(keys.body)), retryButton);
  panel.setAttribute('role', 'status');
  for (const child of main.children) {
    if (child.hidden || child.classList.contains('waking-notice')) continue;
    child.dataset.outageHidden = '';
    child.hidden = true;
  }
  main.prepend(panel);
  heading.focus();
  return true;
}

// Removes the outage panel and shows the page body again.
export function hideOutagePanel() {
  document.querySelector(`.${PANEL_CLASS}`)?.remove();
  for (const child of document.querySelectorAll('[data-outage-hidden]')) {
    child.hidden = false;
    delete child.dataset.outageHidden;
  }
}

// The page the person is on, relative to the frontend root: "events.html" or "admin/events.html".
export function currentPage() {
  const file = location.pathname.split('/').pop() || 'index.html';
  return location.pathname.includes('/admin/') ? `admin/${file}` : file;
}

// The unavailable screen, with the reason and the page to return to.
export function unavailableUrl(reason, next) {
  const params = new URLSearchParams({ reason });
  if (next) params.set('next', next);
  return `${pageUrl('unavailable.html')}?${params}`;
}

// A small non-blocking line while a request is slow: "the server is waking up, wait".
// It is added once, above the page, and hidden when no request is slow any more.
export function watchSlowRequests() {
  let line = null;
  setSlowRequestListener((visible) => {
    if (!line) {
      line = document.createElement('p');
      line.className = 'hint waking-notice';
      line.setAttribute('role', 'status');
      (document.querySelector('.site-main') ?? document.body).prepend(line);
    }
    line.textContent = visible ? t('notice.waking') : '';
    line.hidden = !visible;
  });
}

// Admin pages never say 401 or 403. Any refusal there reads as "Page introuvable".
export function adminErrorMessage(err) {
  if (err instanceof ApiError && [401, 403, 404].includes(err.status)) {
    return t('admin.notFound');
  }
  return errorMessage(err);
}

// Admin pages: a non-staff visitor sees "Page introuvable", then goes to events.html.
// Returns true when the page must stop.
export function refuseNonStaff(profile) {
  if (profile.is_staff) return false;
  showMessage(document.getElementById('not-found'), t('admin.notFound'));
  setTimeout(() => location.replace(pageUrl('events.html')), 2000);
  return true;
}

function toastRegion() {
  let region = document.querySelector('.toast-region');
  if (!region) {
    region = document.createElement('div');
    region.className = 'toast-region';
    region.setAttribute('aria-live', 'polite');
    document.body.append(region);
  }
  return region;
}

export function toast(message, { level = 'info', timeout = 4000 } = {}) {
  const el = document.createElement('div');
  el.className = 'toast';
  el.dataset.level = level;
  el.textContent = message;
  toastRegion().append(el);
  setTimeout(() => el.remove(), timeout);
}

// Opens a modal dialog. Resolves with dialog.returnValue when it closes.
export function openDialog(dialog) {
  const opener = document.activeElement;
  return new Promise((resolve) => {
    dialog.addEventListener(
      'close',
      () => {
        opener?.focus?.();
        resolve(dialog.returnValue);
      },
      { once: true },
    );
    dialog.showModal();
  });
}
